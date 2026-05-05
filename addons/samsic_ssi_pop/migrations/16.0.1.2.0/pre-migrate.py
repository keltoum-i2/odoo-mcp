"""
Pre-migration script for samsic_ssi_pop 16.0.1.2.0

Drops the two columns made redundant by the field merge in 16.0.1.2.0:
  - supervision_connecte  (replaced by the computed field etat_connecte)
  - etat_supervision_global (absorbed into etat_supervision)
"""
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    for col, table in [
        ('supervision_connecte',   'ssi_pop_site'),
        ('etat_supervision_global', 'ssi_pop_site'),
    ]:
        cr.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = %s AND column_name = %s",
            [table, col],
        )
        if cr.fetchone():
            cr.execute("ALTER TABLE %s DROP COLUMN %s" % (table, col))
            _logger.info("pre-migrate 16.0.1.2.0: dropped %s.%s", table, col)
        else:
            _logger.info("pre-migrate 16.0.1.2.0: %s.%s already absent, skipping", table, col)
