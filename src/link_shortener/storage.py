from azure.core.exceptions import ResourceNotFoundError
from azure.data.tables import TableClient
from azure.identity import DefaultAzureCredential

table = TableClient(
    endpoint="https://stlsnyxx01.table.core.windows.net",
    table_name="links",
    credential=DefaultAzureCredential(),
)


def save_link(code, long_link):
    table.create_entity({"PartitionKey": "links", "RowKey": code, "Url": long_link})


def get_link(code):
    try:
        link = table.get_entity("links", code)
        return link["Url"]
    except ResourceNotFoundError:
        return None
