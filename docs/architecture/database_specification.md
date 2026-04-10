# Спецификация целевой PostgreSQL-БД

Документ отражает сокращенную и демонстрационную модель. Полная рабочая структура, внутренние маппинги и служебные детали миграционного контура в публичной версии не публикуются.

## Схемы

- `public` — предметный слой данных после миграции.
- `tech` — технический слой для контроля качества и служебных артефактов.

## Центральная модель

Основная ось предметной схемы:

`patients -> visits -> diagnoses / clinicalnotes`

## Основные сущности

### `patients`

Реестр пациентов с базовыми демографическими атрибутами и датой появления записи в целевом контуре.

Ключевые поля:

- `patient_id`
- `last_name`, `first_name`, `second_name`
- `birth_date`
- `gender`
- `phone`, `address`, `insurance_policy`
- `created_at`

### `visits`

Визиты, госпитализации и обращения.

Ключевые поля:

- `visit_id`
- `patient_id`
- `department_id`
- `history_number`
- `visit_type`
- `start_datetime`, `end_datetime`
- `referring_organization`

### `diagnoses`

Диагнозы по визиту с привязкой к справочнику МКБ-10.

Ключевые поля:

- `diagnosis_id`
- `visit_id`
- `mkb10_code`
- `diagnosis_type`
- `recorded_at`
- `doctor_id`

### `clinicalnotes`

Клинические текстовые записи, привязанные к визиту, типу заметки и автору.

Ключевые поля:

- `note_id`
- `visit_id`
- `note_type_id`
- `note_text`
- `recorded_at`
- `author_id`

## Справочники

- `roles`
- `specializations`
- `departments`
- `clinicalnotetypes`
- `mkb10_codes`
- `users`

## Технический слой

В схеме `tech` формируется таблица `data_quality_issues`, в которую попадают:

- будущие даты рождения;
- неопределенный пол;
- открытые визиты без `end_datetime`;
- слишком короткие клинические заметки.

## Замысел демо-репозитория

Демо воспроизводит архитектурные решения миграционного контура:

- раздельный source/target слой;
- модульные миграторы по сущностям;
- `DLQ` для конфликтных строк;
- preflight-проверки перед загрузкой;
- state/checkpoint для текстовых заметок;
- отдельный quality-слой после загрузки.
