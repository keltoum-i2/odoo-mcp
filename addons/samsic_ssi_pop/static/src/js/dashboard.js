/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const { Component, onWillStart, useState } = owl;

class SsiPopDashboard extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            data: null,
            loading: true,
            filter_zone: false,
            filter_type: false,
            filter_statut: false,
        });
        onWillStart(async () => {
            await this.loadData();
        });
    }

    async loadData() {
        this.state.loading = true;
        const result = await this.orm.call(
            "ssi.pop.site", "get_dashboard_data", [],
            { zone_id: this.state.filter_zone, type_pop_id: this.state.filter_type, statut: this.state.filter_statut }
        );
        this.state.data = result;
        this.state.loading = false;
    }

    async onZoneChange(ev) {
        this.state.filter_zone = ev.target.value ? parseInt(ev.target.value) : false;
        await this.loadData();
    }

    async onTypeChange(ev) {
        this.state.filter_type = ev.target.value ? parseInt(ev.target.value) : false;
        await this.loadData();
    }

    async onStatutChange(ev) {
        this.state.filter_statut = ev.target.value || false;
        await this.loadData();
    }

    getPercentage(count, total) {
        if (!total) return 0;
        return Math.round((count / total) * 100);
    }

    getProgressClass(pct) {
        if (pct >= 80) return "bg-success";
        if (pct >= 50) return "bg-warning";
        return "bg-danger";
    }

    getConformiteClass(count, total) {
        const pct = this.getPercentage(count, total);
        if (pct >= 80) return "o_ssi_chain_ok";
        if (pct >= 40) return "o_ssi_chain_warn";
        return "o_ssi_chain_nok";
    }

    getSubBadgeClass(count, total) {
        const pct = this.getPercentage(count, total);
        if (pct >= 80) return "text-bg-success";
        if (pct >= 40) return "text-bg-warning";
        return "text-bg-danger";
    }

    openPopList(domain_key) {
        const domains = {
            'all': [],
            'ok': [['statut_global', '=', 'ok']],
            'nok': [['statut_global', '=', 'nok']],
            'detection_install_ok': [['detection_installation', '=', 'ok']],
            'detection_mes_ok': [['detection_mise_en_service', '=', 'ok']],
            'detection_statut_ok': [['detection_statut', '=', 'ok']],
            'extinction_tuy_ok': [['install_tuyauterie_bouteille', '=', 'ok']],
            'extinction_statut_ok': [['extinction_statut_global', '=', 'ok']],
            'branchement_ok': [['branchement_bouteille', '=', 'ok']],
            'supervision_ok': [['etat_connecte', '=', 'ok']],
            'plan_reseau_ok': [['plan_reseau', '=', 'ok']],
            'etat_supervision_ok': [['etat_supervision', '=', 'ok']],
            'plans_ok': [['etat_plans_approuves', '=', 'ok']],
            'reception_ok': [['reception_state', '=', 'ok']],
            'reserves_critiques': [['reserve_critique_count', '>', 0]],
        };
        const domain = domains[domain_key] || [];
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Sites POP",
            res_model: "ssi.pop.site",
            views: [[false, "list"], [false, "form"]],
            domain: domain,
        });
    }

    openReservesCritiques() {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Réserves Critiques",
            res_model: "ssi.reserve.tuyauterie",
            views: [[false, "list"], [false, "form"]],
            domain: [
                ['etat_criticite', '=', 'critique'],
                ['state', 'in', ['ouverte', 'en_cours']],
            ],
        });
    }
}

SsiPopDashboard.template = "samsic_ssi_pop.Dashboard";

registry.category("actions").add("ssi_pop_dashboard", SsiPopDashboard);
