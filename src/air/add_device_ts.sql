-- One-time migration for signed air reports (see air_in.py). Run once with
--     mysql -u <admin user> -p air < add_device_ts.sql
-- device_ts records the signed timestamp of each reading. air_in.py rejects any
-- report whose timestamp isn't newer than the newest stored one; the unique key
-- makes that check race-free and keeps max(device_ts) fast. Existing rows keep
-- NULL, which a unique key allows any number of.
alter table readings
    add column device_ts int unsigned null,
    add unique key readings_device_ts (device_ts);
