B=/usr/lib/postgresql/16/bin; P="$B/psql -h /tmp/pg15 -p 5545 -U postgres -q"
su postgres -c "$P -c 'drop database if exists $1' -c 'create database $1'" 2>&1 | grep -v NOTICE
cd /tmp/pg15/sql; for f in db_check_stubs.sql $(ls 0[01][0-9]_*.sql | grep -v "^${2:-019}"); do su postgres -c "$P -v ON_ERROR_STOP=1 -d $1 -f /tmp/pg15/sql/$f" 2>&1 | grep -i error; done
su postgres -c "$P -d $1 -f /tmp/pg15/conc/seed.sql" 2>&1 | grep -i error
