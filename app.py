from flask import Flask
from flask import render_template
from flask import request
from flask import redirect
from flask import url_for
import re
from datetime import datetime
import mysql.connector
from mysql.connector import FieldType
import connect

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
    
dbconn = None
connection = None

sorted_driver_result_data = {}  # Define a global variable to store driver data to access in graph route

def getCursor():
    global dbconn
    global connection
    connection = mysql.connector.connect(user=connect.dbuser, \
    password=connect.dbpass, host=connect.dbhost, \
    database=connect.dbname, autocommit=True)
    dbconn = connection.cursor()
    return dbconn

def calculateRunTotal(runsList):
        updated_run_list = [] 
            
        for run in runsList:
            time = run[8] 
            cone_penalty = run[9]
            wd_penalty = run[10]
            run_total_time = 0

            if time is None: # Time None type handling
                time = 0
            else:
                time = time

            if cone_penalty is None: # Caculate cone penalty value
                cone_penalty = 0
            else:
                cone_penalty = float(5 * cone_penalty)
            
            if wd_penalty is None or wd_penalty == 0: # Caculate wrong direction penalty value
                wd_penalty = 0
            else:
                wd_penalty = float(10 * wd_penalty)

            run_total_time = time + cone_penalty + wd_penalty # Caculate run total time with cone penalty and wrong direction penalty
            updated_run_list.append(run + (run_total_time,))
        return updated_run_list

def driverDataProcess(updatedResultList):
        drivers_competition_data = {} # Initializing and updating the runs arrcording to driver ID

        for item in updatedResultList:# Geting data from the updatedResultList
            driver_id = item[0]
            full_name = f"{item[1]} {item[2]}"
            car = item[3]
            course = item[7]
            date_of_birth = item[11]
            time = item[12]

            if driver_id not in drivers_competition_data:
                if date_of_birth is not None:
                   drivers_competition_data[driver_id] = {'full_name': full_name + " " + "(J)", 'car': car  }
                else:
                    drivers_competition_data[driver_id] = {'full_name': full_name, 'car': car}

            if course not in drivers_competition_data[driver_id] or time < drivers_competition_data[driver_id][course] and time != 0:
                drivers_competition_data[driver_id][course] = time
            elif drivers_competition_data[driver_id][course] == 0 and time == 0:
                drivers_competition_data[driver_id][course] = 'dnf'
            elif time != 0:
                drivers_competition_data[driver_id][course] = time

        return drivers_competition_data

def calculateResultData(driverCompetitionData):
        for driver_id, driver_data in driverCompetitionData.items():
            total_time = 0
            count = 0

            for item in ['A', 'B', 'C', 'D', 'E', 'F']:
                if driver_data.get(item) != 'dnf':
                    total_time += float(driver_data[item])
                    count += 1
                else:
                    driver_data['overall_result'] = 'NQ'
                    break
            else:
                if count < 6:
                    driver_data['overall_result'] = 'NQ'
                else:
                    driver_data['overall_result'] = total_time

        sortedDriverCompetitionData = sorted(driverCompetitionData.items(), key=lambda item: float('inf') if item[1]['overall_result'] == 'NQ' else item[1]['overall_result'])
        
        #print(sortedDriverCompetitionData)
        for driver in range(len(sortedDriverCompetitionData)):
            if driver < 1:
                sortedDriverCompetitionData[driver][1]['award'] = "✪ Cup"
            elif driver <= 4:
                sortedDriverCompetitionData[driver][1]['award'] = "✶ Prize"
        return sortedDriverCompetitionData


@app.route("/")
def home():
    return render_template("base.html")

@app.route("/listdrivers")
def listdrivers():
    connection = getCursor()
    connection.execute("""SELECT d.driver_id, d.first_name, d.surname, d.date_of_birth, d.age, d.caregiver, d.car, c.model, c.drive_class 
                        FROM driver d
                        INNER JOIN car c ON d.car = c.car_num 
                        ORDER BY d.surname, d.first_name;""")
    driverList = connection.fetchall()
    print(driverList)
    return render_template("driverlist.html", driver_list = driverList)    

@app.route("/listcourses")
def listcourses():
    connection = getCursor()
    connection.execute("SELECT * FROM course;")
    courseList = connection.fetchall()

    return render_template("courselist.html", course_list = courseList)

@app.route("/listruns", methods=['POST','GET']) #Need to allow GET method too for times when the page first loads from the link, otherwise get an error
def listruns():

    driver = request.form.get('driver')
    #if driverid can be converted to an integer, convert to integer, otherwise set to None.
    try:
        driver=int(driver)
    except:
        driver=None
    connection = getCursor()
    sql1 = """SELECT d.driver_id, d.first_name, d.surname, c.model, c.drive_class, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd 
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id"""
    #Only insert the where clause if this function call came from a form submit (POST) and the book id is not empty
    if request.method == 'POST' and driver is not None:
        sql2 = "where d.driver_id = %s"
        parameters = (driver,)
    else:
        sql2 = ""
        parameters = ()
    sql3 = """ORDER BY s.course_id;"""
    #Combine all of the SQL parts into one SQL string. SQL2 will be "" if no value passed.  Spaces avoid errors if no space between the strings.
    sql = sql1 + ' ' + sql2 + ' ' +sql3
    #print(sql)
    connection.execute(sql, parameters)
    runsList = connection.fetchall()
    #print(connection.statement)
    connection = getCursor()
    sql="""SELECT DISTINCT driver_id, first_name, surname FROM driver ORDER BY surname, first_name;"""
    connection.execute(sql)
    driverList = connection.fetchall()

    updatedRunList = calculateRunTotal(runsList)
    return render_template("runlist.html", updated_run_list = updatedRunList, driver_list = driverList, driver_id=driver)      #bookid is used to make sure the selected book is shown in the dropdown when the page reloads


@app.route("/listresults")
def listresults():
    connection = getCursor()
    connection.execute("""SELECT d.driver_id, d.first_name, d.surname, c.model, c.drive_class, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd, d.date_of_birth
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id""")
    resultList = connection.fetchall()

    updatedResultList = calculateRunTotal(resultList)
    driverCompetitionData = driverDataProcess(updatedResultList)
    sortedDriverCompetitionData = calculateResultData(driverCompetitionData) 
    return render_template("resultlist.html",driver_competition_data = sortedDriverCompetitionData )
  

@app.route("/graph")
def showgraph():
    connection = getCursor()
    connection.execute("""SELECT d.driver_id, d.first_name, d.surname, c.model, c.drive_class, r.run_num, s.name, r.crs_id, r.seconds, r.cones, r.wd, d.date_of_birth
                FROM driver d INNER JOIN run r ON d.driver_id = r.dr_id 
                INNER JOIN car c ON c.car_num = d.car 
                INNER JOIN course s ON r.crs_id = s.course_id""")
    resultList = connection.fetchall()
    
    updatedResultList = calculateRunTotal(resultList)
    driverCompetitionData = driverDataProcess(updatedResultList)
    sortedDriverCompetitionDatas = calculateResultData(driverCompetitionData) 

    topDriverList = {} 
    for driver_id, driver_data in sortedDriverCompetitionDatas:
            if len(topDriverList) < 5:
                topDriverList[driver_id] = {'full_name': driver_data['full_name'],'overall_result': driver_data['overall_result']}
    
    print(topDriverList)     

    return render_template("top5graph.html", top_driver_list = topDriverList)
    
@app.route("/admin/driversearch")
def driversearch():
    connection = getCursor()
    connection.execute("SELECT * FROM course;")
    resultList = connection.fetchall()
    return render_template("resultlist.html", result_list = resultList)
