import functools
from functools import singledispatchmethod
from typing import Any, Dict, Optional

from metadata.generated.schema.entity.services.connections.database.datalake.azureConfig import (
    AzureConfig,
)
from metadata.generated.schema.entity.services.connections.database.datalake.gcsConfig import (
    GCSConfig,
)
from metadata.generated.schema.entity.services.connections.database.datalake.s3Config import (
    S3Config,
)
from metadata.generated.schema.entity.services.connections.database.datalakeConnection import (
    LocalConfig,
)
from metadata.readers.dataframe.base import DataFrameReader, FileFormatException
from metadata.readers.dataframe.models import DatalakeColumnWrapper
from metadata.readers.file.adls import AZURE_PATH, return_azure_storage_options
from metadata.readers.models import ConfigSource
from metadata.utils.constants import CHUNKSIZE
from metadata.utils.logger import utils_logger

logger = utils_logger()

class ExcelDataFrameReader(DataFrameReader):
    """
    Manage the implementation to read Excel dataframes
    from any source based on its init client.
    """

    @singledispatchmethod
    def _read_excel_dispatch(
        self, config_source: ConfigSource, key: str, bucket_name: str
    ) -> DatalakeColumnWrapper:
        raise FileFormatException(config_source=config_source, file_name=key)

    @_read_excel_dispatch.register
    def _(self, _: GCSConfig, key: str, bucket_name: str) -> DatalakeColumnWrapper:
        from gcsfs import GCSFileSystem
        import pandas as pd

        gcs = GCSFileSystem()
        with gcs.open(f"gs://{bucket_name}/{key}", mode='rb') as file:
            dataframe = pd.read_excel(file)
        return dataframe_to_chunks(dataframe)

    @_read_excel_dispatch.register
    def _(self, _: S3Config, key: str, bucket_name: str) -> DatalakeColumnWrapper:
        import pandas as pd
        from io import BytesIO
        logger.debug("====logger DF_READER_MAP local before read")
        body = self.client.get_object(Bucket=bucket_name, Key=key)["Body"].read()
        file_like = BytesIO(body) 
        df = pd.read_excel(file_like)
        logger.debug("====logger DF_READER_MAP local after read")
        return DatalakeColumnWrapper(dataframes=[df])

    @_read_excel_dispatch.register
    def _(self, _: AzureConfig, key: str, bucket_name: str) -> DatalakeColumnWrapper:
        import pandas as pd

        storage_options = return_azure_storage_options(self.config_source)
        account_url = AZURE_PATH.format(
            bucket_name=bucket_name,
            account_name=self.config_source.securityConfig.accountName,
            key=key,
        )
        dataframe = pd.read_excel(account_url, storage_options=storage_options)
        return dataframe_to_chunks(dataframe)

    @_read_excel_dispatch.register
    def _(
        self,
        _: LocalConfig,
        key: str,
        bucket_name: str,  # unused
    ) -> DatalakeColumnWrapper:
        import pandas as pd
        logger.debug("====logger DF_READER_MAP local before read")
        dataframe = pd.read_excel(key)
        logger.debug("====logger DF_READER_MAP local after read")
        return dataframe_to_chunks(dataframe)

    def _read(self, *, key: str, bucket_name: str, **__) -> DatalakeColumnWrapper:
        return DatalakeColumnWrapper(
            dataframes=self._read_excel_dispatch(
                self.config_source, key=key, bucket_name=bucket_name
            )
        )
