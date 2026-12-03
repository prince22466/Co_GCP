#pip install pyspark
import pyspark
from pyspark.sql import SparkSession

# Create a Spark session distributed version
spark = (
    SparkSession.builder
    .appName("DistributedWordCount")
    .master("spark://master-node:7077")# if master(local[*]) then run Spark locally using all CPU cores
    .getOrCreate()
)


# job logic
rdd = spark.sparkContext.textFile("hdfs:///logs/input.txt") # it must a shared storage palce

counts = (
    rdd
    .flatMap(lambda line: line.lower().split())
    .map(lambda word: (word, 1))
    .reduceByKey(lambda a, b: a + b)
)

counts.saveAsTextFile("hdfs:///logs/output_word_count")

# Show the DataFrame
df.show()

# Stop the Spark session
spark.stop()