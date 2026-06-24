from dotenv import load_dotenv; load_dotenv()
import os, psycopg2

conn = psycopg2.connect(os.environ['DATABASE_URL'])
conn.autocommit = True
cur = conn.cursor()

# Eliminar registros con ISSNs nulos
cur.execute("""
DELETE FROM publindex_homologadas_historial
WHERE homologada_id IN (
    SELECT homologada_id FROM publindex_homologadas
    WHERE issn_print IS NULL AND issn_e IS NULL
)
""")
print(f"Historial sin ISSN eliminado: {cur.rowcount} filas")

cur.execute("""
DELETE FROM publindex_homologadas
WHERE issn_print IS NULL AND issn_e IS NULL
""")
print(f"Homologadas sin ISSN eliminadas: {cur.rowcount} filas")

# Eliminar duplicados: conservar solo el homologada_id más bajo por combinación de ISSNs
cur.execute("""
DELETE FROM publindex_homologadas_historial
WHERE homologada_id IN (
    SELECT homologada_id FROM publindex_homologadas
    WHERE homologada_id NOT IN (
        SELECT MIN(homologada_id)
        FROM publindex_homologadas
        GROUP BY issn_print, issn_e
    )
)
""")
print(f"Historial duplicados eliminado: {cur.rowcount} filas")

cur.execute("""
DELETE FROM publindex_homologadas
WHERE homologada_id NOT IN (
    SELECT MIN(homologada_id)
    FROM publindex_homologadas
    GROUP BY issn_print, issn_e
)
""")
print(f"Homologadas duplicadas eliminadas: {cur.rowcount} filas")

cur.close()
conn.close()
print("Listo")
