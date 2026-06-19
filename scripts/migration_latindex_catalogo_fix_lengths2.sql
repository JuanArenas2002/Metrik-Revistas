-- Fix: columnas VARCHAR(200) que pueden superar ese límite → TEXT
ALTER TABLE latindex_catalogo ALTER COLUMN idioma                TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN tema                  TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN subtema               TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN naturaleza_publicacion TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN naturaleza_organismo   TYPE TEXT;
ALTER TABLE latindex_catalogo ALTER COLUMN correo                TYPE TEXT;
