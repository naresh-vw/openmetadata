#  Copyright 2025 Collate
#  Licensed under the Collate Community License, Version 1.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#  https://github.com/open-metadata/OpenMetadata/blob/main/ingestion/LICENSE
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.

"""
Test GCP Cloud SQL client functionality
"""

import unittest
from unittest.mock import Mock, patch

from metadata.clients.gcp_cloud_sql_client import GcpCloudSqlClient


class TestGcpCloudSqlClient(unittest.TestCase):
    """Test GCP Cloud SQL client"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_config = Mock()
        self.mock_config.gcpCredentials.gcpConfig.type = "gcp_adc"
        self.mock_config.gcpCredentials.gcpConfig.projectId = "test-project"
        self.mock_config.cloudSqlInstance = "test-project:us-central1:test-instance"
        self.mock_config.usePrivateIP = False
        self.mock_config.enableIAMDatabaseAuthentication = True
        self.mock_config.databaseUser = "test-user@test-project.iam"
        self.mock_config.connectionTimeout = 30
        self.mock_config.sslMode = "require"

    @patch("metadata.clients.gcp_cloud_sql_client.default")
    def test_initialize_credentials_adc(self, mock_default):
        """Test initialization with Application Default Credentials"""
        mock_credentials = Mock()
        mock_default.return_value = (mock_credentials, "test-project")
        
        client = GcpCloudSqlClient(self.mock_config)
        
        self.assertEqual(client.credentials, mock_credentials)
        mock_default.assert_called_once()

    def test_get_cloud_sql_connection_string(self):
        """Test getting Cloud SQL connection string"""
        client = GcpCloudSqlClient(self.mock_config)
        result = client.get_cloud_sql_connection_string()
        
        self.assertEqual(result, "test-project:us-central1:test-instance")

    def test_get_database_user(self):
        """Test getting database user"""
        client = GcpCloudSqlClient(self.mock_config)
        result = client.get_database_user()
        
        self.assertEqual(result, "test-user@test-project.iam")

    def test_is_private_ip_enabled(self):
        """Test checking if private IP is enabled"""
        client = GcpCloudSqlClient(self.mock_config)
        result = client.is_private_ip_enabled()
        
        self.assertFalse(result)

    def test_get_ssl_mode(self):
        """Test getting SSL mode"""
        client = GcpCloudSqlClient(self.mock_config)
        result = client.get_ssl_mode()
        
        self.assertEqual(result, "require")

    def test_get_connection_timeout(self):
        """Test getting connection timeout"""
        client = GcpCloudSqlClient(self.mock_config)
        result = client.get_connection_timeout()
        
        self.assertEqual(result, 30)

    def test_is_iam_database_auth_enabled(self):
        """Test checking if IAM database authentication is enabled"""
        client = GcpCloudSqlClient(self.mock_config)
        result = client.is_iam_database_auth_enabled()
        
        self.assertTrue(result)

    @patch("metadata.clients.gcp_cloud_sql_client.default")
    def test_get_access_token(self, mock_default):
        """Test getting access token"""
        mock_credentials = Mock()
        mock_credentials.token = "test-token"
        mock_credentials.valid = True
        mock_default.return_value = (mock_credentials, "test-project")
        
        client = GcpCloudSqlClient(self.mock_config)
        result = client.get_access_token()
        
        self.assertEqual(result, "test-token")


if __name__ == "__main__":
    unittest.main()
