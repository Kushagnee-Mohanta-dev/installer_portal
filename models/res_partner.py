from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_installer = fields.Boolean(
        string="Is Installer", 
        help="Check this box if the contact is a certified installer.",
        default=False
    )
    
    task_count = fields.Integer(
        string="Task Count",
        compute='_compute_task_count',
        compute_sudo=True
    )

    def _compute_task_count(self):
        """Compute the number of tasks for this partner"""
        for partner in self:
            if partner.user_ids:
                partner.task_count = self.env['project.task'].sudo().search_count([
                    '|',
                    ('user_ids', 'in', partner.user_ids.ids),
                    ('partner_id', '=', partner.id)
                ])
            else:
                partner.task_count = 0

    def action_view_installer_tasks(self):
        """Open the tasks view for this installer"""
        self.ensure_one()
        
        domain = [
            ('user_ids', 'in', self.user_ids.ids),
        ]
        
        return {
            'name': _('Tasks for %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'project.task',
            'view_mode': 'kanban,list,form,calendar,pivot,graph,activity',
            'domain': domain,
            'context': {
                'default_user_ids': [(6, 0, self.user_ids.ids)],
            },
            'target': 'current',
        }

    def action_grant_installer_portal_access(self):
        """Grant portal access to installer"""
        self.ensure_one()
        
        if not self.is_installer:
            raise UserError(_("This contact must be marked as an Installer first."))
        
        if not self.email:
            raise UserError(_("Email is required to create portal access."))
        
        # Check if user already exists
        if self.user_ids:
            raise UserError(_("This contact already has a user account."))
        
        # Create portal user using the portal wizard
        wizard = self.env['portal.wizard'].sudo().with_context(
            active_ids=[self.id]
        ).create({})
        
        # Grant access
        for user in wizard.user_ids:
            if user.partner_id == self:
                user.action_grant_access()
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Portal access granted to %s. They can now be assigned to tasks.') % self.name,
                'type': 'success',
                'sticky': False,
            }
        }

    @api.model
    def get_installer_statistics(self):
        """Return installer statistics for the dashboard"""
        Partner = self.env['res.partner'].sudo()
        Task = self.env['project.task'].sudo()
        
        total_installers = Partner.search_count([('is_installer', '=', True)])
        active_installers = Partner.search_count([
            ('is_installer', '=', True),
            ('user_ids', '!=', False)
        ])
        
        installer_users = Partner.search([('is_installer', '=', True)]).mapped('user_ids')
        
        if installer_users:
            pending_jobs = Task.search_count([
                ('user_ids', 'in', installer_users.ids),
                ('custom_state', 'in', ['new', 'in_progress', 'change_requested'])
            ])
            completed_jobs = Task.search_count([
                ('user_ids', 'in', installer_users.ids),
                ('custom_state', 'in', ['approved', 'done'])
            ])
        else:
            pending_jobs = 0
            completed_jobs = 0
        
        return {
            'totalInstallers': total_installers,
            'activeInstallers': active_installers,
            'pendingJobs': pending_jobs,
            'completedJobs': completed_jobs,
        }