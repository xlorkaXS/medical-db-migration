-- Пример патча для случая, когда history_number ошибочно сделали глобально уникальным.

ALTER TABLE IF EXISTS public.visits
DROP CONSTRAINT IF EXISTS visits_history_number_key;

CREATE INDEX IF NOT EXISTS idx_visits_history_number
ON public.visits (history_number);
