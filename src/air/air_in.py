# Source - https://stackoverflow.com/a

# Posted by hewi, modified by community. See post 'Timeline' for change history

# Retrieved 2025-12-25, License - CC BY-SA 4.0

import MySQLdb
import sys
import os
from urllib.parse import parse_qs
sys.path.append("/home/plight/air/")
from privateMysqlConfig import write_user, write_pass

def application(environ, start_response):

    query_string = environ.get('QUERY_STRING','')
    params = parse_qs(query_string)

    temp41 = params.get('t41',None)
    temp55 = params.get('t55',None)
    co2 = params.get('co2',None)
    humidity41 = params.get('h41',None)
    humidity55 = params.get('h55',None)
    particulate1p0 = params.get('p1p0',None)
    particulate2p5 = params.get('p2p5',None)
    particulate4p0 = params.get('p4p0',None)
    particulate10  = params.get('p10' ,None)
    voc = params.get('voc',None)
    nox = params.get('nox',None)

    db = MySQLdb.connect(host='localhost',user=write_user,passwd=write_pass,db='air')
    cursor = db.cursor()

    parameters = (temp41, temp55, co2, humidity41, humidity55, particulate1p0, particulate2p5, particulate4p0, particulate10,voc, nox)

    cursor.execute("insert into readings (temp41, temp55, co2, humidity41, humidity55, particulate1p0, particulate2p5, particulate4p0, particulate10, voc, nox) values(%s, %s, %s,%s,%s,%s,%s,%s,%s,%s,%s)", parameters)
    db.commit()
    num_rows = cursor.fetchone()


    status = '200 OK'
    output = f'success'.encode('utf-8')
    response_headers = [('Content-type', 'text/plain'),
                  ('Content-Length', str(len(output)))]
    start_response(status, response_headers)
    return [output]

