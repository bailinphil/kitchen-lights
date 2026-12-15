# Source - https://stackoverflow.com/a

# Posted by hewi, modified by community. See post 'Timeline' for change history

# Retrieved 2025-12-25, License - CC BY-SA 4.0

import MySQLdb
import sys
import os
sys.path.append("/home/plight/air/")
from privateMysqlConfig import read_user, read_pass

def application(environ, start_response):

    db = MySQLdb.connect(host='localhost',user=read_user,passwd=read_pass,db='air')
    cursor = db.cursor()

    cursor.execute("select * from readings")
    rows = cursor.fetchall()

    output = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Air Quality Readings UPDATED</title>
</head>
<body>
<table>
<tr>
    <th>when</th>
    <th>Temperature (sensor 41)</th>
    <th>Temperature (sensor 55)</th>
    <th>CO2</th>
    <th>Humidity (sensor 41)</th>
    <th>Humidity (sensor 55></th>
    <th>Particulate 1.0</th>
    <th>Particulate 2.5</th>
    <th>Particulate 4.0</th>
    <th>Particulate 10</th>
    <th>VOC</th>
    <th>NOX</th>
    <th>Temperature</th>
    <th>Humidity</th>
    <th>Particulate</th>
</tr>
"""
    for row in rows:
        output += f"""<tr>
    <td>{row[1]}</td>
    <td>{row[2]}</td>
    <td>{row[3]}</td>
    <td>{row[4]}</td>
    <td>{row[5]}</td>
    <td>{row[6]}</td>
    <td>{row[7]}</td>
    <td>{row[8]}</td>
    <td>{row[9]}</td>
    <td>{row[10]}</td>
    <td>{row[11]}</td>
    <td>{row[12]}</td>
    <td>{round((row[2]+row[3])/2.0,2)}</td>
    <td>{round((row[5]+row[6])/2.0,2)}</td>
    <td>{round((row[7]+row[8]+row[9]+row[10])/4.0,2)}</td>
</tr>

"""


    output += """

</body>
</html>
"""




    status = '200 OK'
    output = output.encode('utf-8')
    response_headers = [('Content-type', 'text/html'),
                  ('Content-Length', str(len(output)))]
    start_response(status, response_headers)
    return [output]


if __name__ == "__main__":
    st_resp = lambda a, b: ""
    out = application(None, st_resp)
    print(out[0].decode())
