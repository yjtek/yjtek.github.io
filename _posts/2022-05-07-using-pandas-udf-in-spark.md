---
layout: post
title: How to apply Pandas functions in Spark
categories: []
tags: []
description: 
published: true
fullview: false
comments: true
author: Yong Jian
image: /assets/images/communication-4871207.jpg
---

<!-- ```python 
!apt-get install openjdk-8-jdk-headless -qq > /dev/null
!wget -q https://archive.apache.org/dist/spark/spark-3.2.1/spark-3.2.1-bin-hadoop2.7.tgz
!tar xf spark-3.2.1-bin-hadoop2.7.tgz
!pip install -q findspark

import os
os.environ["JAVA_HOME"] = "/usr/lib/jvm/java-8-openjdk-amd64"
os.environ["SPARK_HOME"] = "/content/spark-3.2.1-bin-hadoop2.7"

import findspark
findspark.init()

from pyspark.sql import SparkSession
spark = SparkSession.builder\
        .master("local")\
        .appName("Colab")\
        .config('spark.ui.port', '4050')\
        .getOrCreate()

from pyspark.sql import functions as F
from pyspark.sql import types as T
from pyspark.sql import window as W

import pandas as pd
from scipy import stats
``` -->

# Introduction

As data flows get larger and more detailed, Spark has basically become an absolute necessity to deal with larger datasets. Working on datasets in the order of `10e9` rows is basically wishful thinking without Spark at the moment. And thankfully, for all unilingual plebs like myself, the Spark team has been kind enough to implement a Python API (Pyspark) on top of the Java/Scala interface, which makes the power of the distributed engine available for wider use. 

In iterations of Spark prior to Spark 2.3, one very major drawback was the reliance on Spark's built in functions for ML tasks, since it was basically impossible to apply Python's wide variety of libraries/functions within Spark. Yes, I know there was the option of writing a custom `udf` to be used by spark, but 2 bottlenecks restricted its applicability: (i) UDFs prior to Spark 3 worked on a one-row-at-a-time basis, which created a large invocation overhead, and (ii) serialization/deserialization of data from/to python was basically impossible on a large scale.

Then Apache Arrow happened, and the world changed. Instead of the `udf()` function, the new `pandas_udf()` API now allows for **vectorised** UDFs, all while keeping serialization costs to a minimum. Don't take my word for it, just look at the head-to-head comparison below:


```python
df = (
    spark
    .range(0, 1000 * 1000)
    .withColumn('id', (F.col('id') / 10000).cast('integer'))
    .withColumn('v', F.rand())
).cache()
print(df.count())
df.show(3)
```

    1000000
    +---+------------------+
    | id|                 v|
    +---+------------------+
    |  0|0.5540853360461911|
    |  0|0.7936001381480104|
    |  0|0.8735733164652011|
    +---+------------------+
    only showing top 3 rows
    


```python
@F.udf('double')
def cdf(v):
    return float(stats.norm.cdf(v))

@F.pandas_udf('double', F.PandasUDFType.SCALAR)
def pandas_cdf(v):
    return pd.Series(stats.norm.cdf(v))

## From spark 3 onwards, F.PandasUDFType is scheduled for deprecation. Use type hinting instead
@F.pandas_udf('double')
def pandas_cdf_2(v: pd.Series) -> pd.Series:
    return pd.Series(stats.norm.cdf(v))
```

```python
%%timeit -r1 -n1
df.withColumn('cumulative_probability', cdf(df.v)).agg(F.count(F.col('cumulative_probability'))).show()
```

    +-----------------------------+
    |count(cumulative_probability)|
    +-----------------------------+
    |                      1000000|
    +-----------------------------+
    
    1 loop, best of 1: 1min 25s per loop



```python
%%timeit -r5 -n5
df.withColumn('cumulative_probability', pandas_cdf(df.v)).agg(F.count(F.col('cumulative_probability'))).collect()
```

    5 loops, best of 5: 577 ms per loop



```python
%%timeit -r5 -n5
df.withColumn('cumulative_probability', pandas_cdf_2(df.v)).agg(F.count(F.col('cumulative_probability'))).collect()
```

    5 loops, best of 5: 523 ms per loop


For a million row dataset doing a basic cdf, the time taken goes from 83s to 0.5s, more than a 100x improvement!

# From Pyspark to Pandas

In the spirit of doing things faster better cheaper, I want to show how we can use each Spark's API can be used in day-to-day computation to exploit this massive speed up. For simplicity, we'll use the following synthetic dataset in the sections below


```python
sdf = spark.createDataFrame([(i, i+1) for i in range(100000)], ['col1', 'col2']).withColumn('index', (F.col('col1')/3).cast('integer'))
sdf.show(5)
```

    +----+----+-----+
    |col1|col2|index|
    +----+----+-----+
    |   0|   1|    0|
    |   1|   2|    0|
    |   2|   3|    0|
    |   3|   4|    1|
    |   4|   5|    1|
    +----+----+-----+
    only showing top 5 rows
    


## Vectorised user defined functions (UDFs) with pandas_udf()

As you can imagine, many things that were not previously viable are now viable thanks to the speed provided by `pandas_udf()`, with a small caveat. Notice how, in the `cdf()` example above, the UDF operated on each value in a series independently. What happens when we have more complex uses? e.g. If I want to standardise a column? Or I want to aggregate by groups within a window? Or I want to apply the function to the entire dataframe? 

The bad news is that the pandas_udf API does not know what your intentions are when you define a UDF, but it does allow you to communicate your intentions up front. Prior to spark 3, this was done via the implementation of various `PandasUDFType`s. You specify a `PandasUDFType.XXX` as an argument in `pandas_udf`, and this informs Spark what the UDF is expected to produce. It quickly became clear that this implementation was not scalable (see [this presentation](https://www.iteblog.com/ppt/sparkaisummit-north-america-2020-iteblog/pandas-udf-and-python-type-hint-in-apache-spark-30-iteblog.com.pdf) for details). 

In the latest Spark 3 implementation, we make use of Python's type hints (available since 3.6X) to tell Spark what we expect from the UDF application, and Spark will intelligently map your function to a UDFType under the hood. The following type hints are available, and an example is provided for each of them below:

- Series to Series
- Iterator of Series to Iterator of Series
- Iterator of Multiple Series to Iterator of Series
- Series to Scalar

### Series to Series

Most straightforward conversion. Takes in series as input, and returns a series as output


```python
@F.pandas_udf(T.FloatType())
def multiply_two_columns(a: pd.Series, b: pd.Series) -> pd.Series:
  return (a * b)

sdf.select('col1', 'col2', 'index', multiply_two_columns(F.col('col1'), F.col('col2'))).show(5)
```

    +----+----+-----+--------------------------------+
    |col1|col2|index|multiply_two_columns(col1, col2)|
    +----+----+-----+--------------------------------+
    |   0|   1|    0|                             0.0|
    |   1|   2|    0|                             2.0|
    |   2|   3|    0|                             6.0|
    |   3|   4|    1|                            12.0|
    |   4|   5|    1|                            20.0|
    +----+----+-----+--------------------------------+
    only showing top 5 rows
    


### Iterator of Series to Iterator of Series

Similar to the Series to Series case, but this applies the function in a loop. While not too different from the Series to Series implementation, this allows you to initialise some state in the function prior to applying it. An example is shown below


```python
from typing import Iterator
import random

@F.pandas_udf(T.FloatType())
def col_with_add_state(iterator: Iterator[pd.Series]) -> Iterator[pd.Series]:
  state = random.random() #some pre-computation as needed
  for value in iterator:
    yield state + value #must use yield instead of return

sdf.select('col1', 'col2', 'index', col_with_add_state(F.col('col1'))).show(5)
```

    +----+----+-----+------------------------+
    |col1|col2|index|col_with_add_state(col1)|
    +----+----+-----+------------------------+
    |   0|   1|    0|              0.03724708|
    |   1|   2|    0|               1.0372471|
    |   2|   3|    0|               2.0372472|
    |   3|   4|    1|               3.0372472|
    |   4|   5|    1|                4.037247|
    +----+----+-----+------------------------+
    only showing top 5 rows
    


### Iterator of Multiple Series to Iterator of Series

This is similar to Iterator of Series to Iterator of Series, but used when you have multiple inputs instead of a single input. Note that 


```python
from typing import Iterator,Tuple
import random

@F.pandas_udf(T.FloatType())
def multiply_two_cols_with_add_state(iterator: Iterator[Tuple[pd.Series, pd.Series]]) -> Iterator[pd.Series]:
  state = random.random()
  for a, b in iterator:
    yield (a * b) + state

sdf.select('col1', 'col2', 'index', multiply_two_cols_with_add_state(F.col('col1'), F.col('col2'))).show(5)
```

    +----+----+-----+--------------------------------------------+
    |col1|col2|index|multiply_two_cols_with_add_state(col1, col2)|
    +----+----+-----+--------------------------------------------+
    |   0|   1|    0|                                   0.5011095|
    |   1|   2|    0|                                   2.5011096|
    |   2|   3|    0|                                   6.5011096|
    |   3|   4|    1|                                   12.501109|
    |   4|   5|    1|                                    20.50111|
    +----+----+-----+--------------------------------------------+
    only showing top 5 rows
    


### Series to Scalar

This is used when you need to make some aggregate i.e. from series to scalar, and is useful when used in conjunction with GroupedData.agg() and Window. Note that you can use this for both returning aggregates with groupby, and with returning scalars in a window function.

Note that return value MUST be either (i) python primitive, or (ii) numpy data type. Partial aggregation is NOT SUPPORTED


```python
# Declare the function and create the UDF
@F.pandas_udf(T.DoubleType())
def mean_udf(s: pd.Series) -> float:
    return s.mean()

sdf.select(mean_udf(F.col('col2'))).show(5) #aggregate full dataframe
sdf.groupBy('index').agg(mean_udf(F.col('col2'))).show(5) #aggregate with groupby
sdf.withColumn('mean_col2', mean_udf(F.col('col2')).over(W.Window.partitionBy('index').rowsBetween(W.Window.unboundedPreceding, W.Window.currentRow))).show(5) #unboundedFollowing
```

    +--------------+
    |mean_udf(col2)|
    +--------------+
    |       50000.5|
    +--------------+
    
    +-----+--------------+
    |index|mean_udf(col2)|
    +-----+--------------+
    |    0|           2.0|
    |    1|           5.0|
    |    2|           8.0|
    |    3|          11.0|
    |    4|          14.0|
    +-----+--------------+
    only showing top 5 rows
    
    +----+----+-----+---------+
    |col1|col2|index|mean_col2|
    +----+----+-----+---------+
    |   0|   1|    0|      1.0|
    |   1|   2|    0|      1.5|
    |   2|   3|    0|      2.0|
    |   3|   4|    1|      4.0|
    |   4|   5|    1|      4.5|
    +----+----+-----+---------+
    only showing top 5 rows
    


## Pandas Function APIs

The pandas_udf() API neatly covers all cases of applying user specified functions to one/many columns to produce a new column/scalar. But what happens when you need to apply a function to an entire dataframe? For this, spark provides a separate API class called the pandas function API, which exposes 3 functions for working with dataframes. 

Internally, the pandas function APIs work on Pyspark `DataFrame` objects, as opposed to the pandas_udf APIs which work on Pyspark `Column` objects. We'll deal with each of these with an example in the sections below

- Group Map
- Map
- Co-grouped Map

### Group Map

In this case, a `Group Map` type aggregation simply returns the same spark dataframe with the appropriate function applied. This is the main application of the pandas function API, and will probably cover like 95% of all uses.

A `split-apply-combine` procedure is happening under the hood: 
  - The spark dataframe is split according to a groupBy
  - We call an `applyInPandas` to apply the defined function onto the split dataframe, which formats the output to the specified schema
  - The output from the underlying pandas executors are recombined into a spark dataframe

Note that in the `split` phase, all data in a group is loaded onto memory, and this can cause OOM exceptions in pandas workers if group sizes are skewed/large.

```python
## Compute without aggregation by group

def subtract_mean(pdf):
    col2_mean = pdf['col2'].mean()
    pdf['col2_new'] = pdf['col2'] - col2_mean
    return pdf

schema = T.StructType([
  T.StructField('index', T.LongType(), True), 
  T.StructField('col1', T.FloatType(), True),
  T.StructField('col2', T.FloatType(), True),
  T.StructField('col2_new', T.FloatType(), True)
])

sdf.groupBy("index").applyInPandas(subtract_mean, schema=schema).show(3)
```

    +-----+----+----+--------+
    |index|col1|col2|col2_new|
    +-----+----+----+--------+
    |    0| 0.0| 1.0|    -1.0|
    |    0| 1.0| 2.0|     0.0|
    |    0| 2.0| 3.0|     1.0|
    +-----+----+----+--------+
    only showing top 3 rows
    



```python
## Filtering

def filter_mean_row(pdf):
    col2_mean = pdf['col2'].mean()
    pdf = pdf.loc[pdf['col2'] == col2_mean]
    return pdf

schema = T.StructType([
  T.StructField('index', T.LongType(), True), 
  T.StructField('col1', T.FloatType(), True),
  T.StructField('col2', T.FloatType(), True),
])

sdf.groupBy("index").applyInPandas(filter_mean_row, schema=schema).show(3)
```

    +-----+----+----+
    |index|col1|col2|
    +-----+----+----+
    |    0| 1.0| 2.0|
    |    1| 4.0| 5.0|
    |    2| 7.0| 8.0|
    +-----+----+----+
    only showing top 3 rows
    



```python
## Compute with aggregation by group
def sum_func(key, pdf):
    col1_sum = pdf.col1.sum()
    return pd.DataFrame([key + (col1_sum,)])

schema = T.StructType([
  T.StructField('index', T.LongType(), True), 
  T.StructField('col1_half_ceil', T.LongType(), True), 
  T.StructField('col1', T.FloatType(), True),
])

sdf.groupBy('index', F.ceil(F.col('col1')/2)).applyInPandas(sum_func, schema=schema).show(5)
```

    +-----+--------------+----+
    |index|col1_half_ceil|col1|
    +-----+--------------+----+
    |    0|             0| 0.0|
    |    0|             1| 3.0|
    |    1|             2| 7.0|
    |    1|             3| 5.0|
    |    2|             3| 6.0|
    +-----+--------------+----+
    only showing top 5 rows
    


### Map

This is to the group map API as the Iterator of Series to Iterator of Series UDF type is similar to Series to Series UDF type. The function is applied row by row, allowing you to initialize some state for use in the function call.

```python
def add_running_number(pdf):
  some_expensive_computation = 3.14
  for row in pdf:
    row['col3'] = row['col1'] + row['col2'] + some_expensive_computation
    yield row
    
schema = T.StructType([
  T.StructField('index', T.LongType(), True), 
  T.StructField('col1', T.FloatType(), True), 
  T.StructField('col2', T.FloatType(), True),
  T.StructField('col3', T.FloatType(), True),
])

sdf.mapInPandas(add_running_number, schema).show(3)
```

    +-----+----+----+----+
    |index|col1|col2|col3|
    +-----+----+----+----+
    |    0| 0.0| 1.0|4.14|
    |    0| 1.0| 2.0|6.14|
    |    0| 2.0| 3.0|8.14|
    +-----+----+----+----+
    only showing top 3 rows
    

### Co-grouped Map

Co-grouped map allows you to apply a function to 2 dataframes (when needed). There has only been 1 use identified for this in the docs, which is the application of `merge_asof` in pandas, since it has no pyspark equivalent. Specifically, we want to make use of `merge_asof` to join on the nearest key, instead of on equal keys. Let's look at an example in pandas:


```python
left = pd.DataFrame({'a_left': [1, 5, 10], 'left_val': ['a', 'b', 'c']})
right = pd.DataFrame({'a_right': [1, 2, 3, 6, 7], 'right_val': [1, 2, 3, 6, 7]})

display(left)
display(right)
```



  <div id="df-d28d1226-c9ed-4375-ae70-55e1ae83c999">
    <div class="colab-df-container">
      <div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>a_left</th>
      <th>left_val</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>1</td>
      <td>a</td>
    </tr>
    <tr>
      <th>1</th>
      <td>5</td>
      <td>b</td>
    </tr>
    <tr>
      <th>2</th>
      <td>10</td>
      <td>c</td>
    </tr>
  </tbody>
</table>
</div>
      <button class="colab-df-convert" onclick="convertToInteractive('df-d28d1226-c9ed-4375-ae70-55e1ae83c999')"
              title="Convert this dataframe to an interactive table."
              style="display:none;">

  <svg xmlns="http://www.w3.org/2000/svg" height="24px"viewBox="0 0 24 24"
       width="24px">
    <path d="M0 0h24v24H0V0z" fill="none"/>
    <path d="M18.56 5.44l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94zm-11 1L8.5 8.5l.94-2.06 2.06-.94-2.06-.94L8.5 2.5l-.94 2.06-2.06.94zm10 10l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94z"/><path d="M17.41 7.96l-1.37-1.37c-.4-.4-.92-.59-1.43-.59-.52 0-1.04.2-1.43.59L10.3 9.45l-7.72 7.72c-.78.78-.78 2.05 0 2.83L4 21.41c.39.39.9.59 1.41.59.51 0 1.02-.2 1.41-.59l7.78-7.78 2.81-2.81c.8-.78.8-2.07 0-2.86zM5.41 20L4 18.59l7.72-7.72 1.47 1.35L5.41 20z"/>
  </svg>
      </button>

  <style>
    .colab-df-container {
      display:flex;
      flex-wrap:wrap;
      gap: 12px;
    }

    .colab-df-convert {
      background-color: #E8F0FE;
      border: none;
      border-radius: 50%;
      cursor: pointer;
      display: none;
      fill: #1967D2;
      height: 32px;
      padding: 0 0 0 0;
      width: 32px;
    }

    .colab-df-convert:hover {
      background-color: #E2EBFA;
      box-shadow: 0px 1px 2px rgba(60, 64, 67, 0.3), 0px 1px 3px 1px rgba(60, 64, 67, 0.15);
      fill: #174EA6;
    }

    [theme=dark] .colab-df-convert {
      background-color: #3B4455;
      fill: #D2E3FC;
    }

    [theme=dark] .colab-df-convert:hover {
      background-color: #434B5C;
      box-shadow: 0px 1px 3px 1px rgba(0, 0, 0, 0.15);
      filter: drop-shadow(0px 1px 2px rgba(0, 0, 0, 0.3));
      fill: #FFFFFF;
    }
  </style>

      <script>
        const buttonEl =
          document.querySelector('#df-d28d1226-c9ed-4375-ae70-55e1ae83c999 button.colab-df-convert');
        buttonEl.style.display =
          google.colab.kernel.accessAllowed ? 'block' : 'none';

        async function convertToInteractive(key) {
          const element = document.querySelector('#df-d28d1226-c9ed-4375-ae70-55e1ae83c999');
          const dataTable =
            await google.colab.kernel.invokeFunction('convertToInteractive',
                                                     [key], {});
          if (!dataTable) return;

          const docLinkHtml = 'Like what you see? Visit the ' +
            '<a target="_blank" href=https://colab.research.google.com/notebooks/data_table.ipynb>data table notebook</a>'
            + ' to learn more about interactive tables.';
          element.innerHTML = '';
          dataTable['output_type'] = 'display_data';
          await google.colab.output.renderOutput(dataTable, element);
          const docLink = document.createElement('div');
          docLink.innerHTML = docLinkHtml;
          element.appendChild(docLink);
        }
      </script>
    </div>
  </div>





  <div id="df-f24d754f-87da-4b92-9ede-7b3599cfc5f3">
    <div class="colab-df-container">
      <div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>a_right</th>
      <th>right_val</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>1</td>
      <td>1</td>
    </tr>
    <tr>
      <th>1</th>
      <td>2</td>
      <td>2</td>
    </tr>
    <tr>
      <th>2</th>
      <td>3</td>
      <td>3</td>
    </tr>
    <tr>
      <th>3</th>
      <td>6</td>
      <td>6</td>
    </tr>
    <tr>
      <th>4</th>
      <td>7</td>
      <td>7</td>
    </tr>
  </tbody>
</table>
</div>
      <button class="colab-df-convert" onclick="convertToInteractive('df-f24d754f-87da-4b92-9ede-7b3599cfc5f3')"
              title="Convert this dataframe to an interactive table."
              style="display:none;">

  <svg xmlns="http://www.w3.org/2000/svg" height="24px"viewBox="0 0 24 24"
       width="24px">
    <path d="M0 0h24v24H0V0z" fill="none"/>
    <path d="M18.56 5.44l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94zm-11 1L8.5 8.5l.94-2.06 2.06-.94-2.06-.94L8.5 2.5l-.94 2.06-2.06.94zm10 10l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94z"/><path d="M17.41 7.96l-1.37-1.37c-.4-.4-.92-.59-1.43-.59-.52 0-1.04.2-1.43.59L10.3 9.45l-7.72 7.72c-.78.78-.78 2.05 0 2.83L4 21.41c.39.39.9.59 1.41.59.51 0 1.02-.2 1.41-.59l7.78-7.78 2.81-2.81c.8-.78.8-2.07 0-2.86zM5.41 20L4 18.59l7.72-7.72 1.47 1.35L5.41 20z"/>
  </svg>
      </button>

  <style>
    .colab-df-container {
      display:flex;
      flex-wrap:wrap;
      gap: 12px;
    }

    .colab-df-convert {
      background-color: #E8F0FE;
      border: none;
      border-radius: 50%;
      cursor: pointer;
      display: none;
      fill: #1967D2;
      height: 32px;
      padding: 0 0 0 0;
      width: 32px;
    }

    .colab-df-convert:hover {
      background-color: #E2EBFA;
      box-shadow: 0px 1px 2px rgba(60, 64, 67, 0.3), 0px 1px 3px 1px rgba(60, 64, 67, 0.15);
      fill: #174EA6;
    }

    [theme=dark] .colab-df-convert {
      background-color: #3B4455;
      fill: #D2E3FC;
    }

    [theme=dark] .colab-df-convert:hover {
      background-color: #434B5C;
      box-shadow: 0px 1px 3px 1px rgba(0, 0, 0, 0.15);
      filter: drop-shadow(0px 1px 2px rgba(0, 0, 0, 0.3));
      fill: #FFFFFF;
    }
  </style>

      <script>
        const buttonEl =
          document.querySelector('#df-f24d754f-87da-4b92-9ede-7b3599cfc5f3 button.colab-df-convert');
        buttonEl.style.display =
          google.colab.kernel.accessAllowed ? 'block' : 'none';

        async function convertToInteractive(key) {
          const element = document.querySelector('#df-f24d754f-87da-4b92-9ede-7b3599cfc5f3');
          const dataTable =
            await google.colab.kernel.invokeFunction('convertToInteractive',
                                                     [key], {});
          if (!dataTable) return;

          const docLinkHtml = 'Like what you see? Visit the ' +
            '<a target="_blank" href=https://colab.research.google.com/notebooks/data_table.ipynb>data table notebook</a>'
            + ' to learn more about interactive tables.';
          element.innerHTML = '';
          dataTable['output_type'] = 'display_data';
          await google.colab.output.renderOutput(dataTable, element);
          const docLink = document.createElement('div');
          docLink.innerHTML = docLinkHtml;
          element.appendChild(docLink);
        }
      </script>
    </div>
  </div>



Here, I want to join the `left` dataframe to the `right` dataframe on column `a` using the nearest possible column. `merge_asof` is a left join by default, and we see that rows on the left are mapped to their nearest-valued rows on the right in column a. 

- a_left: 1 <---> a_right: 1
- a_left: 5 <---> a_right: 3
- a_left: 10 <---> a_right: 7

Note that the merge is done **where a_right <= a_left by default**. You can control this with the `direction` parameter, which takes in 3 possible values: 
- ‘backward’ (default)
- ‘forward’
- ‘nearest’





```python
display(pd.merge_asof(left, right, left_on='a_left', right_on='a_right', direction='backward'))
display(pd.merge_asof(left, right, left_on='a_left', right_on='a_right', direction='forward'))
display(pd.merge_asof(left, right, left_on='a_left', right_on='a_right', direction='nearest'))
```



  <div id="df-bdfd3fee-73f8-483b-9479-e65db761f403">
    <div class="colab-df-container">
      <div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>a_left</th>
      <th>left_val</th>
      <th>a_right</th>
      <th>right_val</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>1</td>
      <td>a</td>
      <td>1</td>
      <td>1</td>
    </tr>
    <tr>
      <th>1</th>
      <td>5</td>
      <td>b</td>
      <td>3</td>
      <td>3</td>
    </tr>
    <tr>
      <th>2</th>
      <td>10</td>
      <td>c</td>
      <td>7</td>
      <td>7</td>
    </tr>
  </tbody>
</table>
</div>
      <button class="colab-df-convert" onclick="convertToInteractive('df-bdfd3fee-73f8-483b-9479-e65db761f403')"
              title="Convert this dataframe to an interactive table."
              style="display:none;">

  <svg xmlns="http://www.w3.org/2000/svg" height="24px"viewBox="0 0 24 24"
       width="24px">
    <path d="M0 0h24v24H0V0z" fill="none"/>
    <path d="M18.56 5.44l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94zm-11 1L8.5 8.5l.94-2.06 2.06-.94-2.06-.94L8.5 2.5l-.94 2.06-2.06.94zm10 10l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94z"/><path d="M17.41 7.96l-1.37-1.37c-.4-.4-.92-.59-1.43-.59-.52 0-1.04.2-1.43.59L10.3 9.45l-7.72 7.72c-.78.78-.78 2.05 0 2.83L4 21.41c.39.39.9.59 1.41.59.51 0 1.02-.2 1.41-.59l7.78-7.78 2.81-2.81c.8-.78.8-2.07 0-2.86zM5.41 20L4 18.59l7.72-7.72 1.47 1.35L5.41 20z"/>
  </svg>
      </button>

  <style>
    .colab-df-container {
      display:flex;
      flex-wrap:wrap;
      gap: 12px;
    }

    .colab-df-convert {
      background-color: #E8F0FE;
      border: none;
      border-radius: 50%;
      cursor: pointer;
      display: none;
      fill: #1967D2;
      height: 32px;
      padding: 0 0 0 0;
      width: 32px;
    }

    .colab-df-convert:hover {
      background-color: #E2EBFA;
      box-shadow: 0px 1px 2px rgba(60, 64, 67, 0.3), 0px 1px 3px 1px rgba(60, 64, 67, 0.15);
      fill: #174EA6;
    }

    [theme=dark] .colab-df-convert {
      background-color: #3B4455;
      fill: #D2E3FC;
    }

    [theme=dark] .colab-df-convert:hover {
      background-color: #434B5C;
      box-shadow: 0px 1px 3px 1px rgba(0, 0, 0, 0.15);
      filter: drop-shadow(0px 1px 2px rgba(0, 0, 0, 0.3));
      fill: #FFFFFF;
    }
  </style>

      <script>
        const buttonEl =
          document.querySelector('#df-bdfd3fee-73f8-483b-9479-e65db761f403 button.colab-df-convert');
        buttonEl.style.display =
          google.colab.kernel.accessAllowed ? 'block' : 'none';

        async function convertToInteractive(key) {
          const element = document.querySelector('#df-bdfd3fee-73f8-483b-9479-e65db761f403');
          const dataTable =
            await google.colab.kernel.invokeFunction('convertToInteractive',
                                                     [key], {});
          if (!dataTable) return;

          const docLinkHtml = 'Like what you see? Visit the ' +
            '<a target="_blank" href=https://colab.research.google.com/notebooks/data_table.ipynb>data table notebook</a>'
            + ' to learn more about interactive tables.';
          element.innerHTML = '';
          dataTable['output_type'] = 'display_data';
          await google.colab.output.renderOutput(dataTable, element);
          const docLink = document.createElement('div');
          docLink.innerHTML = docLinkHtml;
          element.appendChild(docLink);
        }
      </script>
    </div>
  </div>





  <div id="df-57c20ced-12c3-423b-b0bf-a14f37eaf6ce">
    <div class="colab-df-container">
      <div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>a_left</th>
      <th>left_val</th>
      <th>a_right</th>
      <th>right_val</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>1</td>
      <td>a</td>
      <td>1.0</td>
      <td>1.0</td>
    </tr>
    <tr>
      <th>1</th>
      <td>5</td>
      <td>b</td>
      <td>6.0</td>
      <td>6.0</td>
    </tr>
    <tr>
      <th>2</th>
      <td>10</td>
      <td>c</td>
      <td>NaN</td>
      <td>NaN</td>
    </tr>
  </tbody>
</table>
</div>
      <button class="colab-df-convert" onclick="convertToInteractive('df-57c20ced-12c3-423b-b0bf-a14f37eaf6ce')"
              title="Convert this dataframe to an interactive table."
              style="display:none;">

  <svg xmlns="http://www.w3.org/2000/svg" height="24px"viewBox="0 0 24 24"
       width="24px">
    <path d="M0 0h24v24H0V0z" fill="none"/>
    <path d="M18.56 5.44l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94zm-11 1L8.5 8.5l.94-2.06 2.06-.94-2.06-.94L8.5 2.5l-.94 2.06-2.06.94zm10 10l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94z"/><path d="M17.41 7.96l-1.37-1.37c-.4-.4-.92-.59-1.43-.59-.52 0-1.04.2-1.43.59L10.3 9.45l-7.72 7.72c-.78.78-.78 2.05 0 2.83L4 21.41c.39.39.9.59 1.41.59.51 0 1.02-.2 1.41-.59l7.78-7.78 2.81-2.81c.8-.78.8-2.07 0-2.86zM5.41 20L4 18.59l7.72-7.72 1.47 1.35L5.41 20z"/>
  </svg>
      </button>

  <style>
    .colab-df-container {
      display:flex;
      flex-wrap:wrap;
      gap: 12px;
    }

    .colab-df-convert {
      background-color: #E8F0FE;
      border: none;
      border-radius: 50%;
      cursor: pointer;
      display: none;
      fill: #1967D2;
      height: 32px;
      padding: 0 0 0 0;
      width: 32px;
    }

    .colab-df-convert:hover {
      background-color: #E2EBFA;
      box-shadow: 0px 1px 2px rgba(60, 64, 67, 0.3), 0px 1px 3px 1px rgba(60, 64, 67, 0.15);
      fill: #174EA6;
    }

    [theme=dark] .colab-df-convert {
      background-color: #3B4455;
      fill: #D2E3FC;
    }

    [theme=dark] .colab-df-convert:hover {
      background-color: #434B5C;
      box-shadow: 0px 1px 3px 1px rgba(0, 0, 0, 0.15);
      filter: drop-shadow(0px 1px 2px rgba(0, 0, 0, 0.3));
      fill: #FFFFFF;
    }
  </style>

      <script>
        const buttonEl =
          document.querySelector('#df-57c20ced-12c3-423b-b0bf-a14f37eaf6ce button.colab-df-convert');
        buttonEl.style.display =
          google.colab.kernel.accessAllowed ? 'block' : 'none';

        async function convertToInteractive(key) {
          const element = document.querySelector('#df-57c20ced-12c3-423b-b0bf-a14f37eaf6ce');
          const dataTable =
            await google.colab.kernel.invokeFunction('convertToInteractive',
                                                     [key], {});
          if (!dataTable) return;

          const docLinkHtml = 'Like what you see? Visit the ' +
            '<a target="_blank" href=https://colab.research.google.com/notebooks/data_table.ipynb>data table notebook</a>'
            + ' to learn more about interactive tables.';
          element.innerHTML = '';
          dataTable['output_type'] = 'display_data';
          await google.colab.output.renderOutput(dataTable, element);
          const docLink = document.createElement('div');
          docLink.innerHTML = docLinkHtml;
          element.appendChild(docLink);
        }
      </script>
    </div>
  </div>





  <div id="df-035d7ebe-69be-45b4-924a-44a8b4327934">
    <div class="colab-df-container">
      <div>
<style scoped>
    .dataframe tbody tr th:only-of-type {
        vertical-align: middle;
    }

    .dataframe tbody tr th {
        vertical-align: top;
    }

    .dataframe thead th {
        text-align: right;
    }
</style>
<table border="1" class="dataframe">
  <thead>
    <tr style="text-align: right;">
      <th></th>
      <th>a_left</th>
      <th>left_val</th>
      <th>a_right</th>
      <th>right_val</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th>0</th>
      <td>1</td>
      <td>a</td>
      <td>1</td>
      <td>1</td>
    </tr>
    <tr>
      <th>1</th>
      <td>5</td>
      <td>b</td>
      <td>6</td>
      <td>6</td>
    </tr>
    <tr>
      <th>2</th>
      <td>10</td>
      <td>c</td>
      <td>7</td>
      <td>7</td>
    </tr>
  </tbody>
</table>
</div>
      <button class="colab-df-convert" onclick="convertToInteractive('df-035d7ebe-69be-45b4-924a-44a8b4327934')"
              title="Convert this dataframe to an interactive table."
              style="display:none;">

  <svg xmlns="http://www.w3.org/2000/svg" height="24px"viewBox="0 0 24 24"
       width="24px">
    <path d="M0 0h24v24H0V0z" fill="none"/>
    <path d="M18.56 5.44l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94zm-11 1L8.5 8.5l.94-2.06 2.06-.94-2.06-.94L8.5 2.5l-.94 2.06-2.06.94zm10 10l.94 2.06.94-2.06 2.06-.94-2.06-.94-.94-2.06-.94 2.06-2.06.94z"/><path d="M17.41 7.96l-1.37-1.37c-.4-.4-.92-.59-1.43-.59-.52 0-1.04.2-1.43.59L10.3 9.45l-7.72 7.72c-.78.78-.78 2.05 0 2.83L4 21.41c.39.39.9.59 1.41.59.51 0 1.02-.2 1.41-.59l7.78-7.78 2.81-2.81c.8-.78.8-2.07 0-2.86zM5.41 20L4 18.59l7.72-7.72 1.47 1.35L5.41 20z"/>
  </svg>
      </button>

  <style>
    .colab-df-container {
      display:flex;
      flex-wrap:wrap;
      gap: 12px;
    }

    .colab-df-convert {
      background-color: #E8F0FE;
      border: none;
      border-radius: 50%;
      cursor: pointer;
      display: none;
      fill: #1967D2;
      height: 32px;
      padding: 0 0 0 0;
      width: 32px;
    }

    .colab-df-convert:hover {
      background-color: #E2EBFA;
      box-shadow: 0px 1px 2px rgba(60, 64, 67, 0.3), 0px 1px 3px 1px rgba(60, 64, 67, 0.15);
      fill: #174EA6;
    }

    [theme=dark] .colab-df-convert {
      background-color: #3B4455;
      fill: #D2E3FC;
    }

    [theme=dark] .colab-df-convert:hover {
      background-color: #434B5C;
      box-shadow: 0px 1px 3px 1px rgba(0, 0, 0, 0.15);
      filter: drop-shadow(0px 1px 2px rgba(0, 0, 0, 0.3));
      fill: #FFFFFF;
    }
  </style>

      <script>
        const buttonEl =
          document.querySelector('#df-035d7ebe-69be-45b4-924a-44a8b4327934 button.colab-df-convert');
        buttonEl.style.display =
          google.colab.kernel.accessAllowed ? 'block' : 'none';

        async function convertToInteractive(key) {
          const element = document.querySelector('#df-035d7ebe-69be-45b4-924a-44a8b4327934');
          const dataTable =
            await google.colab.kernel.invokeFunction('convertToInteractive',
                                                     [key], {});
          if (!dataTable) return;

          const docLinkHtml = 'Like what you see? Visit the ' +
            '<a target="_blank" href=https://colab.research.google.com/notebooks/data_table.ipynb>data table notebook</a>'
            + ' to learn more about interactive tables.';
          element.innerHTML = '';
          dataTable['output_type'] = 'display_data';
          await google.colab.output.renderOutput(dataTable, element);
          const docLink = document.createElement('div');
          docLink.innerHTML = docLinkHtml;
          element.appendChild(docLink);
        }
      </script>
    </div>
  </div>



Now, what happens when I want to do apply this in pyspark? Obviously the builtin function does not exist, so once again we have to rely on the pandas API. In this case, instead of simply applying to 1 dataset, we are applying to 2, and so we use the co-grouped map API


```python
left_spark = spark.createDataFrame(
    [(1, 'a'), (5, 'b'), (10, 'c')],
    ("a_left", 'left_val'))
right_spark = spark.createDataFrame(
    [(1, 1), (2, 2), (3, 3), (6, 6), (7, 7)],
    ("a_right", "right_val"))

def asof_join_forward(left, right):
    return pd.merge_asof(left, right, left_on="a_left", right_on='a_right', direction='forward')
def asof_join_backward(left, right):
    return pd.merge_asof(left, right, left_on="a_left", right_on='a_right', direction='backward')
def asof_join_nearest(left, right):
    return pd.merge_asof(left, right, left_on="a_left", right_on='a_right', direction='nearest')

schema = T.StructType([
  T.StructField('a_left', T.IntegerType(), True),
  T.StructField('left_val', T.StringType(), True),
  T.StructField('a_right', T.IntegerType(), True),
  T.StructField('right_val', T.IntegerType(), True),
])

(
    left_spark
    .groupby("a_left")
    .cogroup(right_spark.groupby("a_right"))
    .applyInPandas(asof_join_forward, schema=schema)
).show()  

(
    left_spark
    .groupby("a_left")
    .cogroup(right_spark.groupby("a_right"))
    .applyInPandas(asof_join_backward, schema=schema)
).show()  

(
    left_spark
    .groupby("a_left")
    .cogroup(right_spark.groupby("a_right"))
    .applyInPandas(asof_join_nearest, schema=schema)
).show()  
```

    +------+--------+-------+---------+
    |a_left|left_val|a_right|right_val|
    +------+--------+-------+---------+
    |     1|       a|      1|        1|
    |     5|       b|   null|     null|
    |    10|       c|   null|     null|
    +------+--------+-------+---------+
    
    +------+--------+-------+---------+
    |a_left|left_val|a_right|right_val|
    +------+--------+-------+---------+
    |     1|       a|      1|        1|
    |     5|       b|   null|     null|
    |    10|       c|   null|     null|
    +------+--------+-------+---------+
    
    +------+--------+-------+---------+
    |a_left|left_val|a_right|right_val|
    +------+--------+-------+---------+
    |     1|       a|      1|        1|
    |     5|       b|   null|     null|
    |    10|       c|   null|     null|
    +------+--------+-------+---------+
    

Thus far, I have only spoken about the application of this in 1 direction; where you already have some Python code that you want to apply to some Spark dataframe. Of course, the other (and much more powerful) way to think about this is that you can now make use of Spark's computation backend whenever you have a Pandas dataframe that is too large to run on single threaded Python **with pretty much no change in code**. This means no more messing around with trying to set up parallel python instances, or ensuring syncronicity across various executors! 

# Conclusion

In this short post, I have listed and applied the various methods of applying pandas onto a spark dataframe. Whether you are trying to apply some standard python code to a spark dataframe (pandas function API), or a spark column (pandas udf), pyspark has nicely provided the tools to meet your needs.

