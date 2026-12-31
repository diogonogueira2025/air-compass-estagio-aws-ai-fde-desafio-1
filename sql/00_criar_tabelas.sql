CREATE EXTERNAL TABLE IF NOT EXISTS documentos (
  doc_id string,
  titulo string,
  area_responsavel string,
  vigencia_inicio date,
  versao string,
  status string,
  arquivo string
)
STORED AS PARQUET
LOCATION 's3://horizonte-tech-datalake-diogo-sep26/trusted/documentos/';

CREATE EXTERNAL TABLE IF NOT EXISTS chunks (
  doc_id string,
  secao string,
  texto string
)
PARTITIONED BY (status string)
STORED AS PARQUET
LOCATION 's3://horizonte-tech-datalake-diogo-sep26/trusted/chunks/';

MSCK REPAIR TABLE chunks;
