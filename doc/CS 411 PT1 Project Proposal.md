  
**1\. Project Title**  

**Flight Delay Analytics** 

**2\. Project Summary**

The project will be about flight analytics, showing past analytics of different airlines in many areas. The application will refer to raw data that will contain statistics such as flight delays, flight timings, cause of flights, and routes. The application will also allow restricted access to be able to input present flight analytics, in order to keep the data sets of the application accurate. As the application will reference raw data, it will also be able to create different tables with post processing analytics such as historical on-time rate, average delay**,** cancellation rate, most common delay cause, and best departure window. The main problem this project will address is understanding which airline would be the most convenient to select from a specific location for a trip. The post processing analytics can also help make an informed decision for the user about which airline to choose.  

**3\. Creative Components**  
A good creativity component we can implement is as we aggregate the data, we can display visualizations on a United States map that represent where certain airlines have the most flights. In addition, as weather will be another factor that can show the reliability of a flight in a certain area, we can also display certain types of weather metrics such as a heat map for different temperatures. With these temperatures we will use time zones to display aspects of each station. Where you can set a timezone as the universal time or display the time upon arrival. Another creative component of the project will be a reliability score calculator. Rather than making the user have to look through all of the data themselves to make a decision on what airline to choose, they can use the reliability score calculator, where they can put in inputs such as the time of day, airline, location, to get a percentage likelihood of how reliable the flight would be. 

**4\. Usefulness**

There are many useful features of our applications. The majority of the uses will be to help users arrive at their location safely and on time. Thanks to the known history of the airline we can make an educated decision on which airline seems the most safest to them. Added on to the feature of weather users are given most optimal times to fly with the lowest flight risk. The user is also able to constantly change locations or airlines to find which flights seem most appealing. Furthermore, because the users can change the time zones they can explain to family members their time of arrival or time of lift off. While there are many applications out there that are similar, our application stands out by displaying weather and time zones. Thanks to these statistics users can make more safe decisions or avoid flight delays. 

**5\. Realness**

Our first data source is from the Bureau of Transportation Statistics, specifically Airline On-Time Performance. This dataset is available in CSV format and contains one record per domestic flight, including airline, starting and destination airports, schedules times for departure and arrival, delays, cancellations, delay causes, etc. We plan to use about 20 attributes and the table will contain around 100,00 flight records. 

[https://www.bts.gov/browse-statistical-products-and-data/bts-publications/airline-service-quality-performance-234-time](https://www.bts.gov/browse-statistical-products-and-data/bts-publications/airline-service-quality-performance-234-time)

	Our second data source is from the National Centers for Environmental Information, specifically Global Historical Climatiology Network Hourly. This dataset is available in PSV format and contains temperature, precipitation, wind speed, visibility, humidity, and other weather conditions. We will use around 10 attributes and 10,000+ hourly weather records. 

[https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly](https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly)

**6\. Functionality Description**

Our website will allow users to search for and analyze flight reliability information based on airlines, airports, routes, departure times, and weather conditions. A user will first be able to enter information such as their starting airport, destination airport, preferred airline, and approximate departure time. The application will query the database and return relevant historical statistics such as average delay time, cancellation rate, on-time percentage, common causes of delays, and weather conditions associated with flights on that route. Users will also be able to compare multiple airlines or departure windows to determine which option has historically been more reliable.

The application will also include a reliability score that summarizes several statistics into one result. The score will be calculated using factors such as historical delays, cancellations, weather conditions, and time of departure. Users can modify their search inputs and immediately see how the reliability score and other statistics change. In addition, the website will include visualizations such as graphs and a United States map that can display flight activity, airline traffic, delay information, and weather conditions for different regions.

**CRUD Operations:**

**Search and Read:** Any user will be able to search for flights and historical flight information by entering an origin airport, destination airport, airline, date or time range, and other optional filters. The application will read flight and weather information from the database and display the relevant statistics. Users will also be able to search for individual airports and airlines and view their historical performance. For example, a user could search for United Airlines flights from Chicago O'Hare to Los Angeles and view the average delay, cancellation rate, and reliability score for that route.

**Create/Insert:** Restricted users, such as administrators or authorized data managers, will be able to insert new flight information into the database. When new flight records become available, an authorized user could submit a form containing information such as airline, origin airport, destination airport, departure time, arrival time, delay duration, cancellation status, and delay cause. This allows the application's database to continue being updated after the original dataset has been imported. Regular users will also be able to create saved searches or favorite routes. For example, a user who frequently travels between Chicago and New York could save that route so that they can quickly access updated statistics later.

**Update:** Authorized users will be able to update flight records when incorrect or incomplete information needs to be corrected. For example, if a flight record is missing its delay cause or contains an incorrect departure time, an administrator can update the record through an editing form. Users will also be able to update their saved routes by changing information such as their preferred airline, airport, or departure-time window.

**Delete:** Authorized users will be able to delete incorrect, duplicate, or invalid flight records from the database. Regular users will be able to delete saved routes or saved searches that they no longer want associated with their account. The application will therefore contain both public data that users can search and analyze and user-created data that can be modified. The main flight and weather datasets will provide the analytics, while saved searches and administrator tools will provide meaningful CRUD functionality.

**Low-Fidelity UI Mockup:** [https://docs.google.com/presentation/d/1Hf8aJcN-BAbXKGfkHuAKLVDq8-m9QpCkG0OPvi9ECkg/edit?usp=sharing](https://docs.google.com/presentation/d/1Hf8aJcN-BAbXKGfkHuAKLVDq8-m9QpCkG0OPvi9ECkg/edit?usp=sharing) 

**Project Work Distribution:**

Srihan Gullapalli:  
Responsible for the flight data backend and database schema. Srihan will clean and import the Bureau of Transportation Statistics flight dataset, design tables related to flights, airlines, airports, and routes, and create backend queries for statistics such as average delays, cancellation rates, and on-time percentages. Srihan will also help create API endpoints that return flight analytics to the frontend.

Sreeansh Vakiti:  
Responsible for the weather data backend and data integration. Sreeansh will clean and import the NOAA weather dataset, design tables for weather stations and weather observations, and create backend logic that connects airports with nearby weather stations. Sreeansh will also implement queries that combine flight and weather information so the application can analyze how different weather conditions affect flight reliability.

Rick Sun:  
Responsible for the backend application and CRUD functionality. Rick will implement API routes and backend logic for searching the database, inserting new flight information, updating records, deleting records, and managing saved routes or searches. Rick will also work on connecting the frontend to the database.

Adi Chalsani:  
Responsible for frontend development and the creative components. Adi will develop the search interface, results pages, airline comparison interface, interactive visualizations, United States map, and reliability score display. Adi will work with the other members to connect the visualizations to the processed flight and weather information.

