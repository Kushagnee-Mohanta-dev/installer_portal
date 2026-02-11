/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

class InstallerDashboard extends Component {
    static template = "installer_portal.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        
        this.state = useState({
            statistics: {
                totalInstallers: 0,
                activeInstallers: 0,
                pendingJobs: 0,
                completedJobs: 0,
            },
            recentInstallers: [],
            recentJobs: [],
            loading: true,
        });

        onWillStart(async () => {
            await this.loadDashboardData();
        });
    }

    async loadDashboardData() {
        try {
            // Load statistics using the Python method
            const stats = await this.orm.call(
                'res.partner',
                'get_installer_statistics',
                []
            );
            
            this.state.statistics = stats;

            // Load recent installers
            try {
                const installers = await this.orm.searchRead(
                    'res.partner',
                    [['is_installer', '=', true]],
                    ['name', 'email', 'phone', 'user_ids'],
                    { limit: 5, order: 'create_date desc' }
                );
                this.state.recentInstallers = installers;
            } catch (error) {
                console.log('Could not load installers:', error);
                this.state.recentInstallers = [];
            }

            // Load recent jobs
            try {
                const jobs = await this.orm.searchRead(
                    'project.task',
                    [],
                    ['name', 'user_ids', 'stage_id', 'date_deadline'],
                    { limit: 5, order: 'create_date desc' }
                );
                this.state.recentJobs = jobs;
            } catch (error) {
                console.log('Could not load jobs:', error);
                this.state.recentJobs = [];
            }

            this.state.loading = false;
        } catch (error) {
            console.error('Error loading dashboard data:', error);
            this.state.loading = false;
        }
    }

    async openInstallers() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'res.partner',
            views: [[false, 'kanban'], [false, 'list'], [false, 'form']],
            domain: [['is_installer', '=', true]],
            context: { default_is_installer: true },
            name: 'Installers',
        });
    }

    async openJobs() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'project.task',
            views: [[false, 'kanban'], [false, 'list'], [false, 'form']],
            name: 'Installation Jobs',
        });
    }

    async openProducts() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'product.template',
            views: [[false, 'kanban'], [false, 'list'], [false, 'form']],
            name: 'Products',
        });
    }

    async createInstaller() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'res.partner',
            views: [[false, 'form']],
            context: { default_is_installer: true },
            target: 'new',
            name: 'Create Installer',
        });
    }

    async createJob() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'project.task',
            views: [[false, 'form']],
            target: 'new',
            name: 'Create Job',
        });
    }

    getStatusBadge(installer) {
        return installer.user_ids && installer.user_ids.length > 0 
            ? 'success' 
            : 'secondary';
    }

    getStatusText(installer) {
        return installer.user_ids && installer.user_ids.length > 0 
            ? 'Active' 
            : 'Inactive';
    }

    formatDate(date) {
        if (!date) return 'No deadline';
        return new Date(date).toLocaleDateString();
    }
}

// Register the component
registry.category("actions").add("installer_portal.dashboard", InstallerDashboard);