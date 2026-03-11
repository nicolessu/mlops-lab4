import functions_framework
from google.cloud import bigquery, storage
import yaml
import json
import os

PROJECT_ID = "project-ac54e9c7-783e-4d19-958"
DATASET_ID = "staging"

def create_schema_from_yaml(table_schema):
    fields = []
    for field in table_schema:
        if field["type"] == "RECORD":
            subfields = create_schema_from_yaml(field["fields"])
            fields.append(bigquery.SchemaField(field["name"], "RECORD", fields=subfields))
        else:
            fields.append(bigquery.SchemaField(field["name"], field["type"]))
    return fields

def _check_if_table_exists(tableName, tableSchema):
    client = bigquery.Client()
    table_id = f"{PROJECT_ID}.{DATASET_ID}.{tableName}"
    try:
        client.get_table(table_id)
    except Exception:
        schema = create_schema_from_yaml(tableSchema)
        table = bigquery.Table(table_id, schema=schema)
        client.create_table(table)

def _load_table_from_uri(bucket_name, file_name, tableSchema, tableName):
    client = bigquery.Client()
    table_id = f"{PROJECT_ID}.{DATASET_ID}.{tableName}"
    schema = create_schema_from_yaml(tableSchema)
    job_config = bigquery.LoadJobConfig(
        schema=schema,
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
    )
    uri = f"gs://{bucket_name}/{file_name}"
    load_job = client.load_table_from_uri(uri, table_id, job_config=job_config)
    load_job.result()

def streaming(data):
    bucket_name = data["bucket"]
    file_name = data["name"]
    table_name = file_name.split(".")[0]

    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob("schemas.yaml")
    schemas_content = blob.download_as_text()
    schemas = yaml.safe_load(schemas_content)

    if table_name not in schemas:
        print(f"No schema found for table: {table_name}")
        return

    table_schema = schemas[table_name]
    _check_if_table_exists(table_name, table_schema)
    _load_table_from_uri(bucket_name, file_name, table_schema, table_name)

@functions_framework.cloud_event
def hello_gcs(cloud_event):
    data = cloud_event.data
    print(f"Event ID: {cloud_event['id']}")
    print(f"Event type: {cloud_event['type']}")
    print(f"Bucket: {data['bucket']}")
    print(f"File: {data['name']}")
    streaming(data)