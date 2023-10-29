from flask import Flask
from flask import render_template
from flask import request
from flask import redirect
from flask import url_for
from datetime import datetime
from flask import session, redirect, url_for

import re
from datetime import datetime
import mysql.connector
from mysql.connector import FieldType
import connect

app = Flask(__name__)
app.secret_key = 'temp_key'
app.config["TEMPLATES_AUTO_RELOAD"] = True
    
dbconn = None
connection = None

def getCursor():
    global dbconn
    global connection
    connection = mysql.connector.connect(user=connect.dbuser, \
    password=connect.dbpass, host=connect.dbhost, \
    database=connect.dbname, autocommit=True)
    dbconn = connection.cursor()
    return dbconn

def calculateRunTotal(runsList): 
        # Caculate total run time for each run in runsList, Including penalties.
        updated_run_list = [] # Initializing empty list
            
        for run in runsList:
            time = run[8] # Assign values from list
            cone_penalty = run[9]
            wd_penalty = run[10]
            run_total_time = 0

            if time is None: # Check time None, error handling
                time = 0
            else:
                time = time

            if cone_penalty is None: # Check time None, error handling and caculate cone penalty value.
                cone_penalty = 0
            else:
                cone_penalty = float(5 * cone_penalty)
            
            if wd_penalty is None or wd_penalty == 0: # Caculate wrong direction penalty value
                wd_penalty = 0
            else:
                wd_penalty = float(10 * wd_penalty)

            run_total_time = time + cone_penalty + wd_penalty # Caculate run total time with cone penalty and wrong direction penalty
            updated_run_list.append(run + (run_total_time,)) # Add to run total time to the new list
        return updated_run_list

def driverDataProcess(updatedResultList):
        # Process data with individual drivers course data and course time
        drivers_competition_data = {} # Initializing dict for organizing runs arrcording to driver ID

        for item in updatedResultList:# Data from updatedResultList with Run Total
            driver_id = item[0] # Initializing values
            full_name = f"{item[1]} {item[2]}"
            car = item[3]
            course = item[7]
            date_of_birth = item[11]
            time = item[12]

            if driver_id not in drivers_competition_data: # Populating drivers_competition_data dict with driver data
                if date_of_birth is not None: # Identifying young drivers from date field
                   drivers_competition_data[driver_id] = {'full_name': full_name + " " + "(J)", 'car': car  } # Assign "J" tag
                else:
                    drivers_competition_data[driver_id] = {'full_name': full_name, 'car': car}
            
            # Populating drivers_competition_data with individual course data and time
            # Checking if the course is not already in the driver's data or if the new time is less than the existing one
            if course not in drivers_competition_data[driver_id] or time < drivers_competition_data[driver_id][course] and time != 0: 
                drivers_competition_data[driver_id][course] = time # Update course time
            elif drivers_competition_data[driver_id][course] == 0 and time == 0: # Handling no course times ("dnf" case)
                drivers_competition_data[driver_id][course] = 'dnf'
            elif time != 0:
                drivers_competition_data[driver_id][course] = time # Else update course time

        return drivers_competition_data

def calculateResultData(driverCompetitionData): 
        # Caculate qualification of driver runs, their total course time and decide a winner
        for driver_id, driver_data in driverCompetitionData.items():
            total_time = 0
            count = 0

            for item in ['A', 'B', 'C', 'D', 'E', 'F']: # Caculating total time of all courses attempted by a driver
                if driver_data.get(item) != 'dnf': # Checking if course time is not 'dnf'  
                    total_time += float(driver_data[item]) # Add course time total_time
                    count += 1 # Track how many runs have been added in total
                else:
                    driver_data['overall_result'] = 'NQ'  # if course time is 'dnf' then total_time is NQ
                    break
            else:
                if count < 6: # if course count greater than 6
                    driver_data['overall_result'] = 'NQ'   # New value for driver with their overall_result containing'NQ'
                else:
                    driver_data['overall_result'] = total_time #  total time
        
        # Sort dict by overall_result with "NQ" at the bottom of sorted
        sortedDriverCompetitionData = sorted(driverCompetitionData.items(), key=lambda item: float('inf') if item[1]['overall_result'] == 'NQ' else item[1]['overall_result'])
        
        # Assign award value for top 5 drivers from sorted dict
        for driver in range(len(sortedDriverCompetitionData)):
            if driver < 1: # Winner from top of the list
                sortedDriverCompetitionData[driver][1]['award'] = "✪ Cup"
            elif driver <= 4:
                sortedDriverCompetitionData[driver][1]['award'] = "✶ Prize"
        return sortedDriverCompetitionData


@app.route("/")
def home():
    # Home route
    return render_template("base.html")

@app.route("/listdrivers")
def listDrivers(): 
    # List all drivers
    # Get data from database
    connection = getCursor()
    connection.execute("""SELECT d.driver_id, d.first_name, d.surname, d.date_of_birth, d.age, d.caregiver, d.car, c.model, c.drive_class 
                        FROM driver d
                        INNER JOIN car c ON d.car = c.car_num 
                        ORDER BY d.surname, d.first_name;""")
    driverList = connection.fetchall()

    return render_template("driverlist.html", driver_list = driverList)    

@app.route("/driverruns", methods=["GET"])
def driverRuns():
    # Shows drivers runs from the link in listdrivers route
    driver_id = request.args.get('driver_id')

    # Get run data
    connection = getCursor()
    sql = """SELECT d.driver_id, d.first_name, d.surname, c.model, c.drive_class, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd 
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id WHERE d.driver_id = %s;"""
    parameters = (driver_id,)
    connection.execute(sql,parameters)
    runsList = connection.fetchall()   

    updatedRunList = calculateRunTotal(runsList) # Caculate run totals with runsList
    return render_template("runlist.html", driver_id = driver_id, updated_run_list = updatedRunList)    

@app.route("/listcourses")
def listCourses():
    # Show all courses and the course map

    # Get course data
    connection = getCursor()
    connection.execute("SELECT * FROM course;")
    courseList = connection.fetchall()

    return render_template("courselist.html", course_list = courseList)

@app.route("/listruns", methods=['POST','GET']) 
def listRuns():
    # Shows list of runs for given driver ID
    driver = request.form.get('driver') # Assign driver value from form

    try: # If driverid can be converted to an integer, convert to integer, otherwise set to None.
        driver=int(driver)
    except:
        driver=None

    # Get data from database
    connection = getCursor()
    sql1 = """SELECT d.driver_id, d.first_name, d.surname, c.model, c.drive_class, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd 
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id"""
    
    #Only insert the where clause if this function call came from a form submit (POST) and the book id is not empty
    if request.method == 'POST' and driver is not None:
        sql2 = "WHERE d.driver_id = %s"
        parameters = (driver,)
    else:
        sql2 = ""
        parameters = ()
    sql3 = """ORDER BY s.course_id;"""
    sql = sql1 + ' ' + sql2 + ' ' +sql3  # Combine all of the SQL parts into one SQL string. SQL2 will be "" if no value passed.  Spaces avoid errors if no space between the strings.
    connection.execute(sql, parameters)
    runsList = connection.fetchall()

    # Get list of drivers for driver dropdown selection
    sql="""SELECT DISTINCT driver_id, first_name, surname FROM driver ORDER BY surname, first_name;"""
    connection.execute(sql)
    driverList = connection.fetchall()

    updatedRunList = calculateRunTotal(runsList) # Caculate run totals with runsList
    return render_template("runlist.html", updated_run_list = updatedRunList, driver_list = driverList, driver_id=driver)

@app.route("/listresults")
def listResults():
    # Shows overall driver competition results
    connection = getCursor()
    connection.execute("""SELECT d.driver_id, d.first_name, d.surname, c.model, c.drive_class, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd, d.date_of_birth
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id""")
    resultList = connection.fetchall()

    #Caculate run with resultList
    updatedResultList = calculateRunTotal(resultList) # Caculate Run total for each run
    driverCompetitionData = driverDataProcess(updatedResultList) # Compare course runs and assign best of the 2 run for individials drivers
    sortedDriverCompetitionData = calculateResultData(driverCompetitionData) # Caculate overall comp result and and assign prize variable

    #print(sortedDriverCompetitionData)
    return render_template("resultlist.html",driver_competition_data = sortedDriverCompetitionData )
  

@app.route("/graph")
def showGraph():
    # Assign top 5 drivers and their values, show as graph
    connection = getCursor() 
    # Fetch all data
    connection.execute("""SELECT d.driver_id, d.first_name, d.surname, c.model, c.drive_class, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd, d.date_of_birth
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id""")
    resultList = connection.fetchall()
    
    updatedResultList = calculateRunTotal(resultList) # Caculate run total of all runs for every driver
    driverCompetitionData = driverDataProcess(updatedResultList) # Sort best run out of 2 runs and for the 6 courses. 
    sortedDriverCompetitionData = calculateResultData(driverCompetitionData) # Calculate over all results of driver 6 runs 

    topDriverList = {} # Initialize new dict for top 5 drivers from sortedDriverCompetitionDatas
    for driver_id, driver_data in sortedDriverCompetitionData:
            # Assign top 5 values in the sortedDriverCompetitionData into topDriverList 
            if len(topDriverList) < 5: 
                topDriverList[driver_id] = {'full_name': driver_data['full_name'],'overall_result': driver_data['overall_result']}
    #print(topDriverList)
    return render_template("top5graph.html", top_driver_list = topDriverList)


def calculateAge(dob): 
    # Calculate age from todays date and assign date value in format YYYY-MM-DD
    
    if dob is None: # if no date is selected for driver then date age is None
        return None
    try:
        today = datetime.today()
        birth_date = datetime.strptime(dob, '%Y-%m-%d')
        age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
        return age
    except ValueError: # Error handling for wrong format date, The input field can take computer date format as defaults ect
        return None


@app.route("/admin")
def adminHome():  
    # Admin home route  
    return render_template("baseadmin.html")

@app.route("/admin/juniorlist")
def adminJuniorList():
    # Show junior driver list
    juniorDriverDict = {}
    # Get data of all drivers
    connection = getCursor()    
    connection.execute("""SELECT DISTINCT driver_id, first_name, surname, date_of_birth, caregiver, age FROM driver;""")
    driverList = connection.fetchall()

    # Iterate over driverList, and based on a condition, add the driver to juniorDriverDict
    for driver in driverList:
        driver_id = driver[0]  # Assign driver ID
        first_name = driver[1]
        last_name = driver[2]
        dob = driver[3]  # Assign values
        caregiver_id = driver[4]
        driver_age = driver[5]  # Assuming driver_age is correctly assigned

        # condition to check to see if the driver has a dob or a driver_age values, 
        if dob is not None:
            dob_str = dob.strftime('%Y-%m-%d') # Calculate driver age with date of birth
            age = calculateAge(dob_str)
            # Select drivers with an age between 12 and 25
            if age is not None and 12 >= age <= 25:
                # Assign junior driver with values into juniorDriverDict
                juniorDriverDict[driver_id] = {'first_name': first_name, 'last_name': last_name, 'dob': dob_str, 'age': age, 'caregiver_id': caregiver_id}
        # if age exists but not dob, check if driver_id already in juniorDriverDict and add values
        elif driver_age is not None:
            if 12 >= driver_age <= 25:  # Check condition based on driver_age
                if driver_id not in juniorDriverDict.keys():
                    # Assign junior driver with values into juniorDriverDict
                    juniorDriverDict[driver_id] = {'first_name': first_name, 'last_name': last_name, 'dob': None, 'age': driver_age, 'caregiver_id': caregiver_id}

    # Add caregiver name to juniorDriverDict
    for driver in driverList: 
        driver_id = driver[0] 
        full_name = driver[1] + " " + driver[2] # Fullname of driver
        # If caregiver_id value matches driver id from driver list
        for value in juniorDriverDict.values(): 
            if value.get('caregiver_id') is not None and value.get('caregiver_id') == driver_id:
                value['caregiver_name'] = full_name # caregiver_name value into juniorDriverDict - full_name 
            elif value.get('caregiver_id') is None or value.get('caregiver_id') == '':
                value['caregiver_name'] = None # None if the caregiver_id is None or an empty string

    # Sort juniorDriverDict by oldest age and by lastname
    sortedJuniorDriverDict = sorted(juniorDriverDict.items(), key=lambda item: (-item[1]['age'], item[1]['last_name'])) 
    
    return render_template("juniorlist.html", sorted_junior_driver_dict = sortedJuniorDriverDict)

@app.route("/admin/driversearch",  methods=['POST','GET'])
def adminDriverSearch(): 
    # Search drivers by first name, surname or partial text 
    searchList = [] # Initialize new dict for search match
    showDrivers = False # Search results table visibility

    # Driver list for search suggestion
    connection = getCursor()
    connection.execute("""SELECT driver_id, first_name, surname
                        FROM driver;""")
    driverList = connection.fetchall()
    
    if request.method == 'POST': # Check if the request method is POST
        # Get and assign updated run details into database
        driverFullName = request.form.get('driver_name')    
        driverNames = driverFullName.split()

        if len(driverNames) < 2: # Check if driverFullName split has given list with 2 element
            first_name = driverNames[0]
            surname = driverNames[0] # Assign surname as firstname value if no surname is provided
        else:
            first_name = driverNames[0]
            surname = driverNames[1]

        connection = getCursor()
        sql = "SELECT driver_id, first_name, surname FROM driver WHERE first_name LIKE %s OR surname LIKE %s;"
        connection.execute(sql, ('%' + first_name + '%', '%' + surname + '%'))
        searchList  = connection.fetchall()
        print(searchList)
        showDrivers = True

    return render_template("searchdriver.html",driver_list = driverList, search_list = searchList, show_drivers = showDrivers)

# Helper function for add driver and edit runs route
def getCar(): 
    # Fetch all available car and details, Output dict with details 
    connection = getCursor()
    connection.execute("""SELECT DISTINCT c.car_num, c.model, c.drive_class FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
            INNER JOIN car c ON c.car_num = d.car 
            INNER JOIN course s ON r.crs_id = s.course_id""")
    carList = connection.fetchall()

    carDict = {} 
    # Add data into carDict with car values
    for item in carList:
        carDict[item[0]] = {'model': item[1], 'class': item[2]}                
    return carDict

def getCaregiver(): 
    # Fetch all available caregivers and details. Output dict with details 
    connection = getCursor()
    connection.execute("""SELECT DISTINCT driver_id, first_name, surname FROM driver WHERE caregiver IS NULL;""")
    caregiverList = connection.fetchall()

    caregiverDict = {}
    # Add data into caregiverDict with fullname values
    for item in caregiverList:
        caregiverDict[item[0]] = {'first_name': item[1], 'last_name': item[2]}                
    return caregiverDict

def getNewDriverId(): # Generate new driver_id 
        connection = getCursor()
        last_driver_id = connection.execute("""SELECT driver_ID FROM driver ORDER BY driver_ID DESC LIMIT 1""")
        last_driver_id = connection.fetchall()
        new_driver_id = last_driver_id[0][0] + 1    
        return new_driver_id

def addEmptyRuns(driver_id): 
    # Creates 12 empty runs for given driver ID
    courseList = ['A', 'B', 'C', 'D', 'E', 'F']
    runList = [1,2]

    # Iterate over the courseList and runList to add empty runs for each combination
    for course in courseList:
        for run in runList:
            connection = getCursor() 
            sql = "INSERT INTO run (dr_id ,crs_id, run_num, seconds, cones, wd) VALUES (%s, %s, %s, %s, %s, %s)"
            newRuns = (driver_id, course, run, None, None, 0)
            connection.execute(sql, newRuns)


@app.route("/admin/editrunoptions", methods=['POST','GET'])
def adminEditRunOptions(): 
    # Show list of run for drivers and course options to edit runs
    driver = request.form.get('driver_id') # Get data from edit runs form
    courseId = request.form.get('course_id')
    driverRunList = []
    courseRunList = []


    # Driver dropdown list data
    connection = getCursor()
    sql="""SELECT DISTINCT driver_id, first_name, surname FROM driver ORDER BY surname, first_name;"""
    connection.execute(sql)
    driverList = connection.fetchall()

    # Course dropdown list data 
    sql="""SELECT distinct r.crs_id, s.name
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id;"""
    connection.execute(sql)
    courseList = connection.fetchall()

    #  POST with option from dropdown lists
    if request.method == 'POST':
        
        connection = getCursor()
        sql = """SELECT d.driver_id, d.first_name, d.surname, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd 
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id
                WHERE d.driver_id = %s"""
        connection.execute(sql, (driver,))
        driverRunList = connection.fetchall()

        
        connection = getCursor()
        sql = """SELECT d.driver_id, d.first_name, d.surname, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd 
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id
                WHERE r.crs_id = %s"""
        connection.execute(sql, (courseId,))
        courseRunList = connection.fetchall()

        
    return render_template("editoption.html", driver_run_list = driverRunList, course_run_list = courseRunList, driver_list = driverList, course_list = courseList, driver_id=driver, course_id = courseId)

@app.route("/admin/editrunoptions/edit", methods=['POST','GET'])
def adminEditRuns(): 
    # Edit selected run from adminEditRunOptions, edit time, cone and wd values 
    showSucessModal = False
    driverId = session.get('driver_id')
    runNum = session.get('run_num')
    courseId = session.get('course_id')

    if request.method == 'GET':
        # Assigning run details passed into adminEditRuns route via form in editoption.html
        driverId = request.args.get('driver_id')
        runNum = request.args.get('run_num')
        courseId = request.args.get('crs_id')

        session['driver_id'] = driverId # init session data of variables to use in 
        session['run_num'] = runNum
        session['course_id'] = courseId

     # Run information for the run selected from the list in the run options route
    connection = getCursor()
    sql = """SELECT d.driver_id, d.first_name, d.surname, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd 
            FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
            INNER JOIN car c ON c.car_num = d.car 
            INNER JOIN course s ON r.crs_id = s.course_id
            WHERE d.driver_id = %s AND r.run_num = %s AND r.crs_id = %s"""
    connection.execute(sql, (driverId,runNum,courseId))
    editRunList = connection.fetchall()
    print(editRunList)

    if request.method == 'POST': # Get and assign updated run details into database 

        runTime = request.form.get('run_time')
        conesHit = request.form.get('cones_hit')
        wrongDirection = request.form.get('wd')

        for item in editRunList: # Handling case where no value is entered 
            if runTime == '':
                runTime = item[6]
            if conesHit == '':
                conesHit = item[7]
            if wrongDirection == '':
                wrongDirection = item[8]


        connection = getCursor() #
        sql = "UPDATE run SET seconds = %s, cones = %s, wd = %s WHERE dr_id = %s AND crs_id = %s AND run_num = %s"
        connection.execute(sql, (runTime, conesHit, wrongDirection, driverId, courseId, runNum))            
        showSucessModal = True

    return render_template("editruns.html", show_sucess_modal = showSucessModal, edit_run_list = editRunList)

@app.route("/admin/adddrivers", methods=['POST','GET'])
def adminAddDrivers(): 
    # Adds new drivers
    date_of_birth = None # 
    age = None
    caregiver = None
    showSucessModal = False
    showDriverBelowAge = False
    
    if request.method == 'POST': # Check if the request method is POST
        # Get data from form on adddrivers page
        dob = request.form.get('DOB') # Get values from Form
        first_name = request.form.get('first_name')
        surname = request.form.get('surname')
        car_id = request.form.get('car_id')
        age = calculateAge(dob) # Calculate the age based on the date of birth
        driver_id = getNewDriverId()

        # New list with int values and form values
        newDriverList = (driver_id, first_name, surname, date_of_birth, age, caregiver, car_id, dob)
        session['newDriverList'] = newDriverList # Pass list as session data for use in adddriveradditional route
        # print(age)
        
        if age is not None and age <= 11: # Check if new driver is below 11
            showDriverBelowAge = True # Set alert to true
            # Do nothing
        elif age is not None and (12 >= age <= 16): # if driver age 16 to 12 , redirect to Add Driver Additional details.
            return redirect(url_for('adminAddDriverAdditional'))
        else:
            connection = getCursor() # If driver is not junior then add the entry into database
            sql = "INSERT INTO driver (driver_id, first_name, surname, date_of_birth, age, caregiver, car) VALUES (%s, %s, %s, %s, %s, %s, %s)"
            newDriverDetails = (driver_id, first_name, surname, date_of_birth, age, caregiver, car_id)
            connection.execute(sql, newDriverDetails)
            showSucessModal = True
            addEmptyRuns(driver_id) # Add 12 empty runs for Driver ID

            
    return render_template("adddriver.html", car_list=getCar(), caregiver_list=getCaregiver(), show_sucess_modal = showSucessModal, driver_below_age = showDriverBelowAge)

@app.route("/admin/adddrivers/additionaldetails", methods=['POST','GET'])
def adminAddDriverAdditional(): 
    # additional details panel if a junior driver and assign caregiver
    newDriverList = session.get('newDriverList') # Get session data from previous route
    caregiver_id = request.form.get('caregiver_id') # Assign values from and session data: newDriverList 
    driver_id = newDriverList[0] # Assign values
    first_name = newDriverList[1]
    surname = newDriverList[2]
    dob = newDriverList[7] 
    age = calculateAge(dob) # Calculate the age based on the date of birth
    car_id = newDriverList[6]

    showSucessModal = None 
    
    
    if request.method == 'POST': # Check if the request method is POST
        # Data is inserted into driver database with caregiver details
        newJuniorDriverList = (driver_id, first_name, surname, dob, age, caregiver_id, car_id)
        connection = getCursor()             
        sql = "INSERT INTO driver (driver_id, first_name, surname, date_of_birth, age, caregiver, car) VALUES (%s, %s, %s, %s, %s, %s, %s)"
        connection.execute(sql, newJuniorDriverList)
        showSucessModal = True # Set showSuccessModal to True to display the success modal
        addEmptyRuns(driver_id) # Add 12 empty runs for Driver ID

    return render_template("adddriveradditional.html", caregiver_list=getCaregiver(), show_sucess_modal = showSucessModal)