"""
Pre-migration script for samsic_ssi_pop 16.0.1.1.0

Removes all DB artifacts of ssi.supervision and ssi.plan.pop before Odoo's
_process_end tries to clean up orphaned ir.model.fields.selection records,
which would fail because those models no longer exist in the Python registry.

Strategy: collect IDs explicitly at each level, delete ir_model_data FIRST
(so _process_end never sees them), then delete the actual records.
"""
import logging

_logger = logging.getLogger(__name__)


def _purge_model(cr, model_name, table_name):
    """Remove every DB artifact for a deleted Odoo model."""

    # ── 1. Collect model record ID ────────────────────────────────────────
    cr.execute("SELECT id FROM ir_model WHERE model = %s", [model_name])
    row = cr.fetchone()
    if not row:
        _logger.info("pre-migrate: %s not found in ir_model, skipping", model_name)
    model_id = row[0] if row else None

    # ── 2. Collect field IDs ──────────────────────────────────────────────
    cr.execute("SELECT id FROM ir_model_fields WHERE model = %s", [model_name])
    field_ids = [r[0] for r in cr.fetchall()]

    # ── 3. Collect selection IDs ──────────────────────────────────────────
    selection_ids = []
    if field_ids:
        cr.execute(
            "SELECT id FROM ir_model_fields_selection WHERE field_id = ANY(%s)",
            [field_ids],
        )
        selection_ids = [r[0] for r in cr.fetchall()]

    _logger.info(
        "pre-migrate: purging %s — model_id=%s, %d fields, %d selections",
        model_name, model_id, len(field_ids), len(selection_ids),
    )

    # ── 4. Delete ir_model_data FIRST (before the actual records) ─────────
    #     This prevents _process_end from finding orphaned references.
    if selection_ids:
        cr.execute(
            "DELETE FROM ir_model_data "
            "WHERE model = 'ir.model.fields.selection' AND res_id = ANY(%s)",
            [selection_ids],
        )
    if field_ids:
        cr.execute(
            "DELETE FROM ir_model_data "
            "WHERE model = 'ir.model.fields' AND res_id = ANY(%s)",
            [field_ids],
        )
    if model_id:
        cr.execute(
            "DELETE FROM ir_model_data "
            "WHERE model = 'ir.model' AND res_id = %s",
            [model_id],
        )
    # Also remove any direct data records whose model is the deleted model
    cr.execute("DELETE FROM ir_model_data WHERE model = %s", [model_name])

    # ── 5. Delete selection records ───────────────────────────────────────
    if selection_ids:
        cr.execute(
            "DELETE FROM ir_model_fields_selection WHERE id = ANY(%s)",
            [selection_ids],
        )

    # ── 6. Delete field records ───────────────────────────────────────────
    if field_ids:
        cr.execute(
            "DELETE FROM ir_model_fields WHERE id = ANY(%s)",
            [field_ids],
        )

    # ── 7. Delete SQL constraints ─────────────────────────────────────────
    #     ir_model_constraint.model is an integer FK (named 'model', not
    #     'model_id', in this Odoo 16 build).
    if model_id:
        cr.execute(
            "DELETE FROM ir_model_constraint WHERE model = %s",
            [model_id],
        )

    # ── 8. Delete the model record itself ─────────────────────────────────
    if model_id:
        cr.execute("DELETE FROM ir_model WHERE id = %s", [model_id])

    # ── 9. Drop the physical table ────────────────────────────────────────
    cr.execute("DROP TABLE IF EXISTS %s CASCADE" % table_name)


def migrate(cr, version):
    # ── A. Remove ssi.supervision (1-to-1 data embedded in ssi.pop.site) ──
    _purge_model(cr, 'ssi.supervision', 'ssi_supervision')

    # ── B. Migrate ssi.plan.pop data → ssi.pop.site, then remove model ────

    # B1. Check if the physical table still exists.
    cr.execute(
        "SELECT EXISTS ("
        "  SELECT 1 FROM information_schema.tables"
        "  WHERE table_name = 'ssi_plan_pop'"
        ")"
    )
    if cr.fetchone()[0]:
        # B2. Add plan columns to ssi_pop_site (IF NOT EXISTS is safe in PG 10+).
        for col, col_type in [
            ('plan_name',             'varchar(128)'),
            ('plan_livre',            'varchar(3)'),
            ('plan_commentaire',      'text'),
            ('plan_fichier',          'bytea'),
            ('plan_fichier_filename', 'varchar(256)'),
            ('plan_date_soumission',  'date'),
            ('plan_date_approbation', 'date'),
            ('plan_state',            'varchar(32)'),
        ]:
            cr.execute(
                "ALTER TABLE ssi_pop_site ADD COLUMN IF NOT EXISTS %s %s"
                % (col, col_type)
            )

        # B3. Migrate one plan per POP (approved > submitted > revised > rejected).
        cr.execute("""
            UPDATE ssi_pop_site ps
            SET
                plan_name             = p.name,
                plan_livre            = p.plan_livre,
                plan_commentaire      = p.commentaire,
                plan_fichier          = p.fichier_plan,
                plan_fichier_filename = p.fichier_plan_filename,
                plan_date_soumission  = p.date_soumission,
                plan_date_approbation = p.date_approbation,
                plan_state            = p.state
            FROM (
                SELECT DISTINCT ON (pop_id)
                    pop_id, name, plan_livre, commentaire,
                    fichier_plan, fichier_plan_filename,
                    date_soumission, date_approbation, state
                FROM ssi_plan_pop
                ORDER BY pop_id,
                    CASE state
                        WHEN 'approuve' THEN 1
                        WHEN 'soumis'   THEN 2
                        WHEN 'revise'   THEN 3
                        WHEN 'rejete'   THEN 4
                        ELSE 5
                    END,
                    id DESC
            ) p
            WHERE ps.id = p.pop_id
        """)

        # B4. Set etat_plans_approuves from migrated plan_state.
        cr.execute("""
            UPDATE ssi_pop_site
            SET etat_plans_approuves =
                CASE WHEN plan_state = 'approuve' THEN 'ok' ELSE 'nok' END
            WHERE plan_state IS NOT NULL
        """)
