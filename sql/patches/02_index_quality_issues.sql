-- Индекс для ускорения аналитики по quality-слою.

CREATE INDEX IF NOT EXISTS idx_data_quality_issues_entity_issue
ON tech.data_quality_issues (entity_name, issue_code);
