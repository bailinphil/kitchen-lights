import pandas as pd
from sqlalchemy import create_engine
import sys
sys.path.append("/home/plight/air/")
from privateMysqlConfig import read_user, read_pass
import plotly.express as px

# 1. Define your MySQL connection details
host = "localhost"  # Or your server IP
port = "3306"       # Default MySQL port
database = "air"
table_name = "readings"

# 2. Create the connection engine
# Format: mysql+pymysql://username:password@host:port/database
connection_string = f"mysql+pymysql://{read_user}:{read_pass}@{host}:{port}/{database}"
engine = create_engine(connection_string)

# 3. Read the entire table into a DataFrame
query = f"SELECT * FROM {table_name}"
df = pd.read_sql(query, con=engine)
df["Temperature"] = (df["temp55"] + df["temp41"]) / 2.0
df["Humidity"] = (df["humidity41"] + df["humidity55"]) / 2.0
df["Particulate"] = (df["particulate1p0"] + df["particulate2p5"] + df["particulate4p0"] + df["particulate10"]) / 4.0
#df["Particulates"] = 

# turn the data into a graph
fig = px.line(df, x="at_time", y="Temperature", title="Basic Line Plot")
graph_div = fig.to_html(full_html=True, include_plotlyjs="cdn")

# Source - https://stackoverflow.com/a

# Posted by hewi, modified by community. See post 'Timeline' for change history

# Retrieved 2025-12-25, License - CC BY-SA 4.0

def application(environ, start_response):

    # 1. Define your MySQL connection details
    host = "localhost"  # Or your server IP
    port = "3306"       # Default MySQL port
    database = "air"
    table_name = "readings"
    
    # 2. Create the connection engine
    # Format: mysql+pymysql://username:password@host:port/database
    connection_string = f"mysql+pymysql://{read_user}:{read_pass}@{host}:{port}/{database}"
    engine = create_engine(connection_string)
    
    # 3. Read the entire table into a DataFrame
        
    query = f"SELECT * FROM {table_name}"
    df = pd.read_sql(query, con=engine)
    df["Temperature"] = (df["temp55"] + df["temp41"]) / 2.0
    df["Humidity"] = (df["humidity41"] + df["humidity55"]) / 2.0
    df["Particulate"] = (df["particulate1p0"] + df["particulate2p5"] + df["particulate4p0"] + df["particulate10"]) / 4.0

    # turn the data into a graph
    fig = px.line(df, x="at_time", y="Temperature", title="Basic Line Plot")
    graph_div = fig.to_html(full_html=False, include_plotlyjs="cdn")

    output = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Air Quality Readings UPDATED</title>
</head>
<body>
<table>
<th>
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
</th>
</table>
"""
    output += f"""
    {graph_div}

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
