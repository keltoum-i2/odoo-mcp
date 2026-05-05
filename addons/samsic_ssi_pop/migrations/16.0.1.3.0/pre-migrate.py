"""
Pre-migration script for samsic_ssi_pop 16.0.1.3.0

Adds reception_state column to ssi_pop_site and migrates data from ssi_reception:
  - Sets reception_state = 'ok' if any validated reception exists for the POP
  - Sets reception_state = 'nok' otherwise
"""
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    # Add column if not already present
    cr.execute(
        "ALTER TABLE ssi_pop_site ADD COLUMN IF NOT EXISTS reception_state varchar(3)"
    )
    _logger.info("pre-migrate 16.0.1.3.0: ensured reception_state column on ssi_pop_site")

    # Mark OK where a validated reception exists
    cr.execute("""
        UPDATE ssi_pop_site ps
        SET reception_state = 'ok'
        WHERE EXISTS (
            SELECT 1 FROM ssi_reception sr
            WHERE sr.pop_id = ps.id AND sr.state = 'validee'
        )
    """)

    # Default remaining NULLs to nok
    cr.execute("""
        UPDATE ssi_pop_site
        SET reception_state = 'nok'
        WHERE reception_state IS NULL
    """)

    cr.execute("SELECT COUNT(*) FROM ssi_pop_site WHERE reception_state = 'ok'")
    ok_count = cr.fetchone()[0]
    _logger.info("pre-migrate 16.0.1.3.0: reception_state migrated (%d OK)", ok_count)
