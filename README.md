
# Kithusan Albert - COMP636 Web Application Project

## Structure of app (routes & functions)

**List Drivers**

The `/listdrivers` route displays overview of all drivers, and pass relevant driver details to the `driverlist.html` template. 
To show the relevant driver details including assigned caregiver, and car information such as model and drive class. The query required inner join between the `driver` and `car` tables. 

The route pass `driverList` into html page which is an extension of the home page `base.html`. 
In the template I loop through the `driver_list` to populate the table with driver details. It also includes conditions to highlight junior drivers (aged 12 to 25) in yellow.

**Driver Runs** 

This route is used to show driver's run from the `/listdrivers` route. in the previous route, user has option to click on name of drivers via hyperlink, which passes `driver_id` of clicked driver into this route.

In the route, the function completes SQL query for the driver and returns run details without run total. i.e not taking into account of their penalties. 

In this route a helper function `calculateRunTotal` is used to return list with Run Total added for each run. 

The `calculateRunTotal` function calculated the total run time for each run in the provided `runsList`, taking into account any penalties. The function iterates through each run for given list and calculates total time. Taking into consideration of cone penalty, and wrong-direction penalty values. Ensuring proper error handling, such as checking the time, cone penalty, or wrong-direction penalty values are `None`. If any of these values are missing, the function assigns a default value of 0.

The function adds the original run data along with the newly calculated total run time to a new list called `updated_run_list`. The `updatedRunList` variable is passed to the template and iterated through to display the drivers runs. 

**List Course & List Runs**

The `/listcourses` displays all courses and associated map image. The template `courselist.html` iterate through the `course_list` and displays table with the respective course name and an image with `img src`html tag. In the route, the function completes SQL query for all data from Course database. The values are then used to display details and image. The data field `image` contains filename.gif as text format for the corresponding course. Using this name I used `img src` html tag with \static\filename.gif as file location url. 

The `/listruns` display a list of runs for a specified Driver ID. The route function uses helper function `calculateRunTotal` with SQL query data to get the run totals for the Driver ID. The template `runlist.html` iterate through the `updatedRunList` created by `calculateRunTotal` 
I aslo fetches a list of distinct drivers with SQL called `driverList`, used for populating the driver dropdown list.

**List Results**

The `/listresults` route calculates and displays the overall driver competition results. Using SQL queried data, the fetched data is stored in the `resultList` variable. The data is then processed through helper functions `calculateRunTotal` to calculate run total, further processes the data by calling the `driverDataProcess` helper function, which compares course runs, selects the best of the 2 runs of the course for the driver and assigns them to drivers individual course.

Finally, the `calculateResultData` helper function, which calculates the overall competition results for all 6 course. Decides any "NQ" drivers and sort drivers based on lowest overall time and "NQ" drivers at the bottom. With the sorted list, I assign `award` value to top 5 drivers from the sorted list, consisting of 1 winner and 4 prizes. This was done by picking the top most 5 entries from the sorted list. 

The function passes the `sortedDriverCompetitionData`to the template to display the list of driver competition results, including the overall competition time and assigned prize value. I hightlight the 1st place `award` value in yellow for user visual confirmation.

**Graph**

The `/graph` route display a graph showcasing the top five drivers and their respective competition time. This route essentially uses the same helper functions mentioned above to receive `sortedDriverCompetitionData`.
`sortedDriverCompetitionData` contains complete data of driver competition data and sorted by lowest competition time. 

The function then initializes a new dictionary, `topDriverList`, and populates it with top most 5 entries from the `sortedDriverCompetitionData`. The new dictionary receives only the driver's name and competition time as values.

Finally, `topDriverList` is pass to the template where the dictionary is iterated through and set up the necessary array values of driver names and competition times. A bar graph displaying the top 5 drivers based on their overall competition time is rendered using Plotly charting library and custom layout is defined for better visibility of graph.

## Admin Features Routes

I created new base template `baseadmin.html` which has all the admin options in the navigation, the admin panel is accessible via one link on the public view. I decided to do this as there is a clear separation of navigation for the functions.

I thought about adding all the public view function links into admin navigation, as they should have access to all functions. But if implemented, it would take the same number of clicks as a user to access the routes. A possible implementation could be a drop-down list in the admin view to route to public view access.

**Edit Runs**

The `/admin/editrunoptions` route is used to display a list of runs for drivers or a course. The result is a table with runs of user selection that has an edit option. the option allow the editing of the run. 

When user selects a option, the route receives a POST request, it create SQL query for all runs of selected option. Run lists for the selected driver or the selected course is rendered.

In the editoption.html template i iterate Run list from SQL Query, in here i where I added additional option `Edit`, which is a submit button with hidden input fields with the run data, such as `driver_id`,`run_number`,`course_id`. 

As the user clicks edit, the form submission as GET request, making it easier to handle the data within the `/admin/editrunoptions/edit` route. 
The route receives a GET request. Update the run with new values, when a POST request is made. 
In the  `/admin/editrunoptions/edit` route, the function `adminEditRuns` retrieves data from `if method is GET` for `driverId`, `runNum`, and `courseId`.  
The function creates a list by retrieving the run information via an SQL query with a GET request. Presents a summary page with run details and input fields to update the run.

The `/admin/editrunoptions/edit` route is for editing any selected run from the `/admin/editrunoptions` page. User can edit time, cone, and wrong-direction values. 
When user submits their update, via `if method is POST` , it updates the database with the modified run details and any details left blank with previous values of the run.

I could have added another function to do the editing in the `/admin/editrunoptions` route but this would've made the route very cluttered and difficult to manage the code. I made the decision to create a new route `/admin/editrunoptions/edit`which only handles the editing of selected run.

**Add Driver** 

The `/admin/adddrivers` route is used to add new drivers. User is asked for new driver details such as name, car and date of birth.

Firstly, when a user enters the details and submits, check if the method is POST and retrieve the entered data from the form on the `adddrivers.html` page. Using the retrieve data, calculate the age using the provided date of birth, the helper function `calculateAge` is called to calculate age of new driver. If no date is entered or the date entered is over 16 then the function proceeds to insert the data into the database and add 12 empty runs with `addEmptyRuns` helper function. 

When a driver being added is over 12 years old and under 16 years old, the function redirects to `/admin/adddrivers/additionaldetails`. The `adminAddDriverAdditional` function handles additional details for the junior driver and asks the user to assign a caregiver, which is a required field. This route also retrieves previous data entered using client-side sessions in Flask.

The data from `/admin/adddrivers` route form is obtained using `newDriverList = session.get('newDriverList')`, where the required values are reassigned, and the request method is checked. I spent some time to exploring various methods of passing data between routes, including attempting to utilize the Flask `{% include route %}` using global variables, hidden input fields, However, these efforts were unsuccessful for me. but ultimately very happy with using Session feature, only downside was the app required a session key, which was hardcoded for the purpose of the assignment `app.secret_key  = 'temp_key'` 

The routes use also use other helper functions such as `getCar`, `getCaregiver`, `calculateAge`, `getNewDriverId` and `addEmptyRuns` to facilitate various functionalities within the route and dropdown selections.

`getCar` return a list of Car Id and Car details
`getCaregiver` returns a list of Cargiver ID and Full Names
`calculateAge` returns age for given date of birth
`getNewDriverId` returns a new Driver ID, incremented of 1 from the last driver ID.
`addEmptyRuns` adds 2 empty runs for each course for a given Driver ID (12 total empty runs)

The date picker was made to be selected via the visual date picker (no keyboard entries) as users can type random years that would crash the app. Couldn't find a solution on time for this issue. As a workaround, I made the decision to not allow keyboard entries.

**Driver Search**

The `/admin/driversearch` route is used to search drivers by first name, surname, or partial text. On html page load the `showDrivers` value is set to False. Which hides the result table as no driver would'be been searched on load or returned by route. 

The route receives a POST request, the function obtains the input from the search bar and splits the input text to extract the first name and surname. If only one name is provided, it assigns both the first name and surname the same value. Then SQL query to retrieves the matching drivers, after this setting the `showDrivers` to True to display the search results table.

The route passes list of drivers to provide suggestions for the search bar's autocompletion feature. Which is done with bootstrap Data List on search inputs. I implement this and hyperlink to `/driverruns`route to view all drivers runs. 
This gives a better user experience by enabling the autocompletion feature within the search bar and a good use case after finding a driver.


**App Structure Diagram**
![Diagram](https://github.com/kithusan-albert/Motorkhana-COMP636WebApp/assets/139725319/336d377f-8b7e-4960-9244-d53f3310d000)

## Assumption and Design Decision:

**Navigation panel:** Implemented easy to see and user-friendly navigation bar below the title, this was to facilitate easy access by centring the links and making it responsive when resized.

**Driver list HTML:** Used striped bootstrap table to easier distinguish drivers at a glance.

**Displaying the RunList:** I utilized the Jinja `loop.first` attribute to filter the drivers' Name, ID, and car details as sub header. I faced challenges in managing the set of values from the `driver_list`.  With the use of the Jinja `loop.first`, I explored to obtain only the first value of the list, making it good alternative approaches for specific values required for driver details header, instead of creating a new list with the route.

**Calculating run time:** While working on '/listruns' I initially attempted to manipulate the data using Jinja to calculate penalty values, but didn't get desired results, leading to a confusion and a dead end. I realized the necessity of using Python in the route to calculate the `RunTotal`. Following this I created a helper function `calculateRunTotal` and passed the `runList` table to calculate the `RunTotal`.

**Organising driver run data:** After calculating the `RunTotal` for each run, I created two other functions, First is`driverDataProcess` compare the driver's 2 runs per course and assign the best of the two runs. I utilized a dictionary with the driver ID as the key and the values as course. By iterating through the list with RunTotal values, I assigned the runs total time (with penalty) to the new dictionary based on conditions.

Using the data out of driverDataProcess, I created function `calculateResultData` with it I calculated the `totaltime` of drivers 6 runs, handle cases where drivers didn't complete all 6 runs.  I utilized a dictionary with the driver ID as the key and values as best time of all 6 course, name and car. Within this function I also added `award` value for top 5 drivers. This was done by sorting the new dictionary by lowest total time and assigning the value to the top 5 results. 

**Bargraph:** In the /graph route, I used the functions mentioned about to get list with `totaltime` with sorted lowest total time. I utilized another dictionary to pass top 5 drivers with values of full name and overall results. Utilized this dictionary to display the bargraph.

**Templates:** I utilize the same temple, when possible, to reduce clutter, I utilized the `runlist.html` template to display the driver runs in the `/driverruns` and `/listruns` routes. `/driverruns`route shows run of driver when user clicks on driver name in List drivers' route. 

**SQL query for driver list:** To leave out the 'car_num' column from the driver list table required specifying individual column names during the selection (`SELECT` ) process, as using (`SELECT * FROM`) would include all columns. There wasn't a direct SQL query to exclude the `car_num`column. The only feasible option was to insert the data into another table and then drop the column, but this additional step seemed unnecessary. Thus, I determined it was preferable to specify individual columns in the SELECT query.

I was initially curious about this because it appeared to be something that SQL should be capable of doing, but it turned out not to be as straightforward. Although I attempted a query like (`SELECT * EXPECT (car_num) FROM driver`), or it wasn't supported in SQL Server. It was more practical to explicitly specify the columns I needed in the SELECT query.

**Courses:** I assumed that there would be only 6 courses for the competition.

**Drivers** I assumed that drivers younger than 11 should not be added via the add driver feature, as they do not meet the criteria for junior drivers. I did not make an exception, given that certain features explicitly highlight junior drivers aged 12 to 25, implying that drivers below 12 can be classified as regular drivers.

## Database questions:

 1. What SQL statement creates the car table and defines its three fields/columns?
 
 `CREATE TABLE IF NOT EXISTS car (
car_num INT PRIMARY KEY NOT NULL,
model VARCHAR(20) NOT NULL,
drive_class VARCHAR(3) NOT NULL
);`

 2. Which line of SQL code sets up the relationship between the car and driver tables?
    
`FOREIGN KEY (car) REFERENCES car(car_num)`

 4. Which 3 lines of SQL code insert the Mini and GR Yaris details into the car table?

`
INSERT INTO car VALUES
(11,'Mini','FWD'),
(17,'GR Yaris','4WD')`

 4. Suppose the club wanted to set a default value of ‘RWD’ for the driver_class field. What 
specific change would you need to make to the SQL to do this? (Do not implement this
change in your app.)

`drive_class VARCHAR(3) NOT NULL DEFAULT 'RWD'`


 6. Suppose logins were implemented. Why is it important for drivers and the club admin to 
access different routes? As part of your answer, give two specific examples of problems 
that could occur if all of the web app facilities were available to everyone?

Club administrators have higher privileged access, which allows for editing of sensitive data for the club, drivers should not be allowed to access admin route access. Possible problems that can include mismatch of data and loss of data integrity, drivers having access to admin routes could result in unwanted data tampering or even loss of competition data. 

This could lead to loss of trust in the competition and club for driver. If drivers have the possibly to access other drivers' data and make changes. This would be a huge flaw in the app design. By implementing separate login systems for drivers and the club admin, the application can ensure that each user group has access only to the features and data they require, Principle of least privilege should be taken into consideration when dealing with data access.

## The checkered flag is an emoji 🏁, no references


