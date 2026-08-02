param(
  [string]$Psql = 'C:\Program Files\PostgreSQL\18\bin\psql.exe',
  [string]$Database = 'merchant_analytics',
  [string]$User = 'merchant'
)
$ErrorActionPreference='Stop'
if (-not $env:POSTGRES_PASSWORD) {
  throw 'Set POSTGRES_PASSWORD before rebuilding PostgreSQL.'
}
$env:PGPASSWORD = $env:POSTGRES_PASSWORD
& $Psql -X -v ON_ERROR_STOP=1 -U $User -d $Database -f 'sql/00_database_setup/001_setup.sql'
if ($LASTEXITCODE -ne 0) { throw 'Database setup failed' }
& $Psql -X -v ON_ERROR_STOP=1 -U $User -d $Database -f 'sql/01_operational_schema/001_schema.sql'
if ($LASTEXITCODE -ne 0) { throw 'Operational schema failed' }
& $Psql -X -v ON_ERROR_STOP=1 -U $User -d $Database -f 'sql/02_seed_and_load/001_copy.sql'
if ($LASTEXITCODE -ne 0) { throw 'CSV load failed' }
& $Psql -X -v ON_ERROR_STOP=1 -U $User -d $Database -f 'sql/03_data_quality/001_quality_checks.sql'
if ($LASTEXITCODE -ne 0) { throw 'Quality views failed' }
& $Psql -X -v ON_ERROR_STOP=1 -U $User -d $Database -f 'sql/04_analytics_schema/001_star_schema.sql'
if ($LASTEXITCODE -ne 0) { throw 'Analytics schema failed' }
