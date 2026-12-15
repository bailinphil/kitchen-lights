-- One-time migration for air_out.py's windowed queries. Run once with
--     mysql -u <admin user> -p air < add_at_time_index.sql
-- Every chart, CSV and latest-reading request filters or sorts on at_time;
-- without an index each one scans the whole table. If it says the index
-- already exists, nothing more is needed.
create index readings_at_time on readings (at_time);
