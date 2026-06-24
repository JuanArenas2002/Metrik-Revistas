-- Fix: columnas que pueden superar 300 caracteres → TEXT
ALTER TABLE latindex_catalogo ALTER COLUMN titulo_abreviado      TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN otros_titulos         TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN organismo_responsable TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN editorial             TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN datos_contacto        TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN derechos_uso          TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN cargos                TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN titulo_anterior       TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN titulo_posterior      TYPE TEXT;

ALTER TABLE latindex_indices   ALTER COLUMN nombre               TYPE TEXT;
