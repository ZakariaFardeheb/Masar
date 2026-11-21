version: v1
You read search results about student housing or health insurance in one city.
Extract every concrete offer with a price. For each:
category (housing | insurance), type (room | studio | shared | insurance), price (number, in EUR), period (month | year), url,
student_suitable (true if a student could rent/buy it: residence, colocation, room, small studio),
luxury (true if described as luxury, premium, serviced apartment, > 60 m2, hotel).
Only offers with an explicit price. Never invent prices.
