/** @odoo-module **/

import { Group } from "@web/views/relational_model";
import { KanbanModel } from "@web/views/kanban/kanban_model";

/**
 * All ok/nok selection fields on ssi.pop.site offered as group-by options.
 * Without a contextual suffix the grouped headers would all read "OK" / "NOK"
 * regardless of which field is active.
 */
const SSI_STATUT_LABELS = {
    detection_statut: "Détection",
    extinction_statut_global: "Extinction",
    etat_supervision: "Supervision",
    statut_global: "Statut Global",
    reception_state: "Réception",
    etat_plans_approuves: "Plans",
};

// ── Patch 1 : Group.prototype.setup ─────────────────────────────────────────
// Appends "– FieldLabel" to displayName for ssi.pop.site groups.
// Runs for BOTH list and kanban views (KanbanGroup calls super.setup() which
// ends up here), so the suffix is applied exactly once for every view type.

const originalGroupSetup = Group.prototype.setup;

Group.prototype.setup = function (...args) {
    originalGroupSetup.apply(this, args);
    try {
        const resModel = this.list?.resModel || this.model?.resModel;
        if (resModel !== "ssi.pop.site") {
            return;
        }
        const suffix = SSI_STATUT_LABELS[this.groupByField?.name || ""];
        if (suffix && this.displayName) {
            this.displayName = `${this.displayName} – ${suffix}`;
        }
    } catch {
        // Silently preserve normal behavior.
    }
};

// ── Patch 2 : KanbanGroup.prototype.setup ────────────────────────────────────
// Appends a live "(N)" record count to displayName for kanban columns only.
// The list view already renders the count natively via its renderer template,
// so adding it there would show it twice.
//
// We redefine displayName as an instance accessor (getter + setter) so the
// count stays current when records are dragged between columns — this.count
// is always the live value on the group object.

const KanbanGroupProto = KanbanModel.Group.prototype;
const originalKanbanSetup = KanbanGroupProto.setup;

KanbanGroupProto.setup = function (...args) {
    // originalKanbanSetup internally calls super.setup() → our patched
    // Group.prototype.setup above → displayName is already "OK – Extinction"
    // by the time we get here.
    originalKanbanSetup.apply(this, args);
    try {
        const resModel = this.list?.resModel || this.model?.resModel;
        if (resModel !== "ssi.pop.site") {
            return;
        }
        if (!SSI_STATUT_LABELS[this.groupByField?.name || ""]) {
            return;
        }
        // Capture the suffixed base name (e.g. "OK – Extinction").
        let base = this.displayName;
        // Replace the instance data property with an accessor so `this.count`
        // is read live on every access rather than being frozen at setup time.
        Object.defineProperty(this, "displayName", {
            configurable: true,
            get: () => `${base} (${this.count})`,
            // Accept reassignments (e.g. during drag-drop) so nothing breaks.
            set: (val) => { base = val; },
        });
    } catch {
        // Silently preserve normal behavior.
    }
};
