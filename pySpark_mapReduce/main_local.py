#pip install pyspark
import pyspark
from pyspark.sql import SparkSession

# Create a Spark session distributed version
spark = (
    SparkSession.builder
    .appName("LoacalWordCount")
    .master("local[*]")# if master(local[*]) then run Spark locally using all CPU cores
    .getOrCreate()
)


events = [
    {"user_id": "u1", "country": "PL", "event": "click"},
    {"user_id": "u2", "country": "DE", "event": "view"},
    {"user_id": "u3", "country": "PL", "event": "purchase"},
    {"user_id": "u4", "country": "FR", "event": "click"},
    {"user_id": "u5", "country": "DE", "event": "click"},
]

rdd = spark.sparkContext.parallelize(events)

"""
# count of purchase of each country
counts = (
    rdd
    .filter(lambda x: x["event"] == "purchase")
    .map(lambda x: (x["country"], 1))
    .reduceByKey(lambda a, b: a + b)
)
"""

"""
# count  of (country, event)
counts = (
    rdd
    .map(lambda x: ((x["country"],x["event"]), 1))
    .reduceByKey(lambda a, b: a + b)
)
"""

"""
# count  of (country, date)
counts = (
    rdd
    .filter(lambda x: x["event"] == "purchase")
    .map(lambda x: ((x["country"],x["date"]), 1))
    .reduceByKey(lambda a, b: a + b)
)
"""


"""
# top N users by actitivy
def country_count_pairs(rows):
    users = users_bc.value
    for row in rows:
        country = users.get(row["user_id"])
        if country is not None:
            yield (country, 1)


counts = (
    rdd
    .mapPartitions(country_count_pairs)
    .reduceByKey(lambda a, b: a + b)
)
"""

users = {
    "u1": {"country": "PL"},
    "u2": {"country": "DE"},
    "u3": {"country": "FR"},
}


"""
join by broadcast and map
users_bc = spark.sparkContext.broadcast(users)# this is not rdd object

enriched = (
    rdd
    .map(lambda x: {**x,"country" : users_bc.value[x["user_id"]]["country"]})
)
"""



"""
# join 2 RDDs
events_pair = (
    events_rdd
    .map(lambda x : (x["user_id"]:x))
)

users_pair = (
    users_rdd
    .map(lambda x : (x["user_id"]:x))
)

joined = (
    events_pair
    .join(users_pair))#for RDD .join(), each element must be a tuple pair,
                        # The join groups matching keys and returns (key, (left_value, right_value))

enriched = joined.map(lambda x : {**x[1][0],**x[1][1]})

enriched.collect()
"""

"""
#find items with threshold, could be used to detect data skew
skewed_users = (
    rdd
    .map(lambda x: (x["user_id"], 1))
    .reduceByKey(lambda a, b: a + b)
    .filter(lambda x: x[1] > 2)
    .map(lambda x: x[0])
)

skewed_users.collect()
"""

"""
#salting
hot_users = {"bot_1"}
num_salts = 3

salted_counts = (
    rdd
    .map(lambda x: (
        (
            x["user_id"],
            random.randint(0, num_salts - 1) if x["user_id"] in hot_users else 0
        ),
        1
    ))
    .reduceByKey(lambda a, b: a + b)
)

salted_counts looks like:
(("bot_1", 0), 2)
(("bot_1", 1), 1)
(("bot_1", 2), 2)
(("u1", 0), 1)
(("u2", 0), 1)

final_counts = (
    salted_counts
    .map(lambda x : (x[0][0],x[1]))
    .reduceByKey(lambda a, b: a + b)
)

"""


"""
def count_country_in_partition(iterator):
    local_counts = defaultdict(int)

    # loop over events in this partition
    # count country locally
    for event in iterator:
        local_counts[event["country"]] += 1

    # yield country, count for each local result
    for country, count in local_counts.items():
        yield (country, count)
    #mapPartitions requires 
    #function takes an iterator of records
    #returns an iterable/iterator of output records, 
    # yield (prefered, because it avoids building a huge output list in memory.)
    # return list
    # return iterator


counts = (
    rdd
    .mapPartitions(count_country_in_partition)
    .reduceByKey(lambda a, b: a + b)
)

counts.collect()
"""



"""
distinct_users = (
    rdd
    .map(lambda x: ((x["country"], x["user_id"]), 1))
    .reduceByKey(lambda a, b: a) # remove duplicates
    .map(lambda x: (x[0][0], 1))
    .reduceByKey(lambda a, b: a + b)
)
"""



spark.stop()
