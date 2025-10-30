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
GCP Cloud SQL client for authentication and connection management
"""

import json
import os
from typing import Optional

from google.auth import default
from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from metadata.generated.schema.entity.services.connections.database.common.gcpCloudSqlConfig import (
    GcpCloudSqlConfiguration,
)
from metadata.utils.logger import ingestion_logger

logger = ingestion_logger()


class GcpCloudSqlClient:
    """
    GCP Cloud SQL client for handling authentication and connection management
    """

    def __init__(self, config: GcpCloudSqlConfiguration):
        self.config = config
        self.credentials = None
        self._initialize_credentials()

    def _initialize_credentials(self) -> None:
        """Initialize GCP credentials based on configuration"""
        try:
            gcp_config = self.config.gcpConfig.gcpConfig

            if hasattr(gcp_config, "type"):
                if gcp_config.type == "gcp_adc":
                    # Use Application Default Credentials
                    self.credentials, project_id = default()
                    logger.info(f"Using Application Default Credentials for GCP Cloud SQL (Project: {project_id})")
                    
                    # If projectId is not provided in config but we got it from ADC, use it
                    if not gcp_config.projectId and project_id:
                        gcp_config.projectId = project_id
                        logger.info(f"Using project ID from Application Default Credentials: {project_id}")
                elif gcp_config.type == "gcp_credential_path":
                    # Use credentials from file path
                    if hasattr(gcp_config, "path"):
                        self.credentials = service_account.Credentials.from_service_account_file(
                            gcp_config.path
                        )
                        logger.info(f"Using GCP credentials from file: {gcp_config.path}")
                elif gcp_config.type == "service_account":
                    # Use service account credentials from values
                    if hasattr(gcp_config, "privateKey"):
                        service_account_info = {
                            "type": "service_account",
                            "project_id": gcp_config.projectId,
                            "private_key_id": gcp_config.privateKeyId,
                            "private_key": gcp_config.privateKey,
                            "client_email": gcp_config.clientEmail,
                            "client_id": gcp_config.clientId,
                            "auth_uri": getattr(gcp_config, "authUri", "https://accounts.google.com/o/oauth2/auth"),
                            "token_uri": getattr(gcp_config, "tokenUri", "https://oauth2.googleapis.com/token"),
                        }
                        self.credentials = service_account.Credentials.from_service_account_info(
                            service_account_info
                        )
                        logger.info("Using GCP service account credentials")
                elif gcp_config.type == "external_account":
                    # Use external account credentials (workload identity federation)
                    if hasattr(gcp_config, "audience"):
                        external_account_info = {
                            "type": "external_account",
                            "audience": gcp_config.audience,
                            "subject_token_type": getattr(gcp_config, "subjectTokenType", "urn:ietf:params:oauth:token-type:jwt"),
                            "token_url": getattr(gcp_config, "tokenURL", "https://sts.googleapis.com/v1/token"),
                            "credential_source": getattr(gcp_config, "credentialSource", {}),
                        }
                        self.credentials = Credentials.from_authorized_user_info(external_account_info)
                        logger.info("Using GCP external account credentials (workload identity federation)")
                else:
                    logger.warning(f"Unknown GCP credential type: {gcp_config.type}")
                    # Fallback to Application Default Credentials
                    self.credentials, project_id = default()
                    logger.info(f"Falling back to Application Default Credentials for GCP Cloud SQL (Project: {project_id})")
                    
                    # If projectId is not provided in config but we got it from ADC, use it
                    if not gcp_config.projectId and project_id:
                        gcp_config.projectId = project_id
                        logger.info(f"Using project ID from Application Default Credentials: {project_id}")
            else:
                logger.warning("No GCP credential type specified, using Application Default Credentials")
                # Fallback to Application Default Credentials
                self.credentials, project_id = default()
                logger.info(f"Using Application Default Credentials for GCP Cloud SQL (Project: {project_id})")
                
                # If projectId is not provided in config but we got it from ADC, use it
                if not gcp_config.projectId and project_id:
                    gcp_config.projectId = project_id
                    logger.info(f"Using project ID from Application Default Credentials: {project_id}")

            # Handle service account impersonation if configured
            if hasattr(self.config.gcpConfig, "gcpImpersonateServiceAccount"):
                impersonate_config = self.config.gcpConfig.gcpImpersonateServiceAccount
                if hasattr(impersonate_config, "impersonateServiceAccount") and impersonate_config.impersonateServiceAccount:
                    from google.auth import impersonated_credentials
                    target_principal = impersonate_config.impersonateServiceAccount
                    lifetime = getattr(impersonate_config, "lifetime", 3600)
                    
                    # Validate target principal format
                    if not target_principal or "@" not in target_principal:
                        raise ValueError(f"Invalid target principal for impersonation: {target_principal}. Must be a valid service account email.")
                    
                    self.credentials = impersonated_credentials.Credentials(
                        source_credentials=self.credentials,
                        target_principal=target_principal,
                        target_scopes=["https://www.googleapis.com/auth/cloud-platform"],
                        lifetime=lifetime,
                    )
                    logger.info(f"Using impersonated credentials for: {target_principal}")
                else:
                    logger.warning("Service account impersonation configured but no target principal specified")

        except Exception as e:
            logger.error(f"Failed to initialize GCP credentials: {e}")
            raise
        
        # Validate that we have a project ID
        if not gcp_config.projectId:
            raise ValueError("GCP Project ID is required but not provided. Please set projectId in the configuration or ensure Application Default Credentials are properly configured.")

    def get_access_token(self) -> str:
        """Get access token for Cloud SQL authentication"""
        try:
            if not self.credentials:
                raise ValueError("No credentials available")

            # Check if credentials are valid
            if not self.credentials.valid:
                # Try to refresh if credentials are expired
                if self.credentials.expired:
                    # Check if credentials can be refreshed (has refresh_token or is refreshable)
                    if hasattr(self.credentials, 'refresh_token') and self.credentials.refresh_token:
                        self.credentials.refresh(Request())
                    elif hasattr(self.credentials, 'refresh'):
                        # For service account credentials, they can be refreshed without refresh_token
                        self.credentials.refresh(Request())
                    else:
                        raise ValueError("Credentials are expired and cannot be refreshed")

            # Get access token
            if hasattr(self.credentials, "token") and self.credentials.token:
                return self.credentials.token
            else:
                # Request a new token if not available
                if hasattr(self.credentials, 'refresh'):
                    self.credentials.refresh(Request())
                    return self.credentials.token
                else:
                    raise ValueError("Unable to obtain access token from credentials")

        except Exception as e:
            logger.error(f"Failed to get access token: {e}")
            raise

    def get_cloud_sql_connection_string(self) -> str:
        """Get Cloud SQL connection string"""
        return self.config.cloudSqlInstance

    def get_database_user(self) -> Optional[str]:
        """Get database user for IAM authentication"""
        return getattr(self.config, "databaseUser", None)

    def is_private_ip_enabled(self) -> bool:
        """Check if private IP is enabled"""
        return getattr(self.config, "usePrivateIP", False)

    def get_ssl_mode(self) -> str:
        """Get SSL mode configuration"""
        return getattr(self.config, "sslMode", "require")

    def get_connection_timeout(self) -> int:
        """Get connection timeout"""
        return getattr(self.config, "connectionTimeout", 30)

    def is_iam_database_auth_enabled(self) -> bool:
        """Check if IAM database authentication is enabled"""
        return getattr(self.config, "enableIAMDatabaseAuthentication", True)
