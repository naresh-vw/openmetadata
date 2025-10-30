#!/bin/bash
#  Copyright 2021 Collate
#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#  http://www.apache.org/licenses/LICENSE-2.0
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.

echo "Initializing OpenMetadata Server...";
echo "    ||||||| "
echo "  ||||   ||||      ____ "
echo " ||||     ||||    / __ \ "
echo " ||||     ||||   | |  | | _ __    ___  _ __ "
echo " |||||   |||||   | |  | || '_ \  / _ \| '_ \ "
echo " |||||||||||||   | |__| || |_) ||  __/| | | | "
echo " |||||||||||||    \____/ | .__/  \___||_| |_| "
echo " ||| ||||| |||    __  __ | |    _              _         _ "
echo " |||  |||  |||   |  \/  ||_|   | |            | |       | | "
echo " |||   |   |||   | \  / |  ___ | |_  __ _   __| |  __ _ | |_  __ _ "
echo " |||       |||   | |\/| | / _ \| __|/ _\` | / _\` | / _\` || __|/ _\` | "
echo " ||| || || |||   | |  | ||  __/| |_| (_| || (_| || (_| || |_| (_| | "
echo " ||| ||||| |||   |_|  |_| \___| \__|\__,_| \__,_| \__,_| \__|\__,_| "
echo "  ||||||||||| "
echo "    ||||||| "
echo "Starting OpenMetadata Server"
# Check if secrets.env exists and source it
if [ -f /vault/secrets/secrets.env ]; then
    source /vault/secrets/secrets.env

    # Create SSL directory
    mkdir -p /opt/visionwaves/sql_ssl
    chmod 700 /opt/visionwaves/sql_ssl

    # Extract and save SSL certificates if provided through environment variables
    if [ ! -z "$MYSQL_KEYSTORE" ]; then
        echo "$MYSQL_KEYSTORE" | base64 -d > /opt/visionwaves/sql_ssl/keystore.p12
        chmod 600 /opt/visionwaves/sql_ssl/keystore.p12
    fi

    if [ ! -z "$MYSQL_TRUSTSTORE" ]; then
        echo "$MYSQL_TRUSTSTORE" | base64 -d > /opt/visionwaves/sql_ssl/truststore.p12
        chmod 600 /opt/visionwaves/sql_ssl/truststore.p12
    fi
else
    echo "Warning: /vault/secrets/secrets.env not found, skipping SSL certificate setup."
fi

echo /opt/openmetadata/mysql_ssl/keystore64.p12 | base64 -d >  /opt/openmetadata/mysql_ssl/keystore.p12

chmod 600  /opt/openmetadata/mysql_ssl/keystore.p12
 
echo /opt/openmetadata/mysql_ssl/truststore64.p12 | base64 -d >  /opt/openmetadata/mysql_ssl/truststore.p12

chmod 600  /opt/openmetadata/mysql_ssl/truststore.p12
 


./bin/openmetadata-server-start.sh conf/openmetadata.yaml

