"""
Pre-migration script for samsic_ssi_pop 16.0.1.4.0

Drops the plan workflow columns made redundant by the simplification in 16.0.1.4.0:
  - plan_state        (5-state workflow replaced by etat_plans_approuves ok/nok)
  - plan_name
  - plan_livre
  - plan_commentaire
  - plan_fichier
  - plan_fichier_filename
  - plan_date_soumission
  - plan_date_approbation

etat_plans_approuves is already stored in the DB with ok/nok values — no data
migration needed for it.
"""
import logging

_logger = logging.getLogger(__name__)

_COLS_TO_DROP = [
    'plan_state',
    'plan_name',
    'plan_livre',
    'plan_commentaire',
    'plan_fichier',
    'plan_fichier_filename',
    'plan_date_soumission',
    'plan_date_approbation',
]


def migrate(cr, version):
    for col in _COLS_TO_DROP:
        cr.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = 'ssi_pop_site' AND column_name = %s",
            [col],
        )
        if cr.fetchone():
            cr.execute("ALTER TABLE ssi_pop_site DROP COLUMN %s" % col)
            _logger.info("pre-migrate 16.0.1.4.0: dropped ssi_pop_site.%s", col)
        else:
            _logger.info("pre-migrate 16.0.1.4.0: ssi_pop_site.%s already absent, skipping", col)
