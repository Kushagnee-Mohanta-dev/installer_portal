from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ProjectTask(models.Model):
    _inherit = 'project.task'

    custom_state = fields.Selection([
        ('new', 'New'),
        ('in_progress', 'In Progress'),
        ('change_requested', 'Changes Requested'),
        ('approved', 'Approved'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='new', required=True, tracking=True)

    def _get_or_create_stage(self, stage_name, project_id=None):
        """Get or create a stage with the given name"""
        Stage = self.env['project.task.type']
        
        stage_sequence = {
            'New': 1,
            'In Progress': 5,
            'Changes Requested': 7,
            'Approved': 10,
            'Done': 15,
            'Cancelled': 20,
        }
        
        if project_id:
            stage = Stage.search([
                ('name', '=', stage_name),
                '|', ('project_ids', '=', False), ('project_ids', 'in', [project_id])
            ], limit=1)
        else:
            stage = Stage.search([('name', '=', stage_name)], limit=1)
        
        if not stage:
            vals = {
                'name': stage_name,
                'sequence': stage_sequence.get(stage_name, 50),
                'fold': stage_name in ['Done', 'Cancelled'],
            }
            if project_id:
                vals['project_ids'] = [(4, project_id)]
            
            stage = Stage.sudo().create(vals)
        
        return stage

    def _sync_stage_with_custom_state(self):
        """Synchronize stage_id with custom_state"""
        self.ensure_one()
        
        state_to_stage = {
            'new': 'New',
            'in_progress': 'In Progress',
            'change_requested': 'Changes Requested',
            'approved': 'Approved',
            'done': 'Done',
            'cancelled': 'Cancelled',
        }
        
        stage_name = state_to_stage.get(self.custom_state)
        if stage_name:
            project_id = self.project_id.id if self.project_id else None
            stage = self._get_or_create_stage(stage_name, project_id)
            if stage and self.stage_id != stage:
                self.env.cr.execute(
                    "UPDATE project_task SET stage_id = %s WHERE id = %s",
                    (stage.id, self.id)
                )
                self.invalidate_recordset(['stage_id'])

    def action_set_in_progress(self):
        """Transition from New to In Progress"""
        for task in self:
            if task.custom_state != 'new':
                raise UserError(_("You can only set tasks to 'In Progress' from 'New' state."))
            task.write({'custom_state': 'in_progress'})
            task._sync_stage_with_custom_state()

    def action_request_change(self):
        """Transition from In Progress to Changes Requested"""
        for task in self:
            if task.custom_state != 'in_progress':
                raise UserError(_("You can only request changes from 'In Progress' state."))
            task.write({'custom_state': 'change_requested'})
            task._sync_stage_with_custom_state()

    def action_approve(self):
        """Transition from In Progress to Approved"""
        for task in self:
            if task.custom_state != 'in_progress':
                raise UserError(_("You can only approve tasks from 'In Progress' state."))
            task.write({'custom_state': 'approved'})
            task._sync_stage_with_custom_state()

    def action_mark_done(self):
        """Transition from Approved to Done"""
        for task in self:
            if task.custom_state != 'approved':
                raise UserError(_("You can only mark tasks as done from 'Approved' state."))
            task.write({'custom_state': 'done'})
            task._sync_stage_with_custom_state()

    def action_cancel(self):
        """Cancel task from New or In Progress"""
        for task in self:
            if task.custom_state not in ['new', 'in_progress']:
                raise UserError(_("You can only cancel tasks from 'New' or 'In Progress' state."))
            task.write({'custom_state': 'cancelled'})
            task._sync_stage_with_custom_state()

    def action_reset_to_new(self):
        """Reset from Changes Requested back to New"""
        for task in self:
            if task.custom_state != 'change_requested':
                raise UserError(_("You can only reset to 'New' from 'Changes Requested' state."))
            task.write({'custom_state': 'new'})
            task._sync_stage_with_custom_state()

    @api.model
    def _name_search(self, name='', domain=None, operator='ilike', limit=None, order=None):
        """Override to allow searching for installers when assigning tasks"""
        if domain is None:
            domain = []
        return super()._name_search(name=name, domain=domain, operator=operator, limit=limit, order=order)

    @api.model_create_multi
    def create(self, vals_list):
        """Ensure all tasks have display_in_project = True and sync stage"""
        for vals in vals_list:
            if 'custom_state' not in vals:
                vals['custom_state'] = 'new'
            
            vals['display_in_project'] = True
        
        tasks = super(ProjectTask, self).create(vals_list)
        
        for task in tasks:
            task._sync_stage_with_custom_state()
        
        return tasks

    def write(self, vals):
        """Override write to ensure display_in_project stays True and sync stage"""
        if 'display_in_project' in vals and not vals['display_in_project']:
            vals['display_in_project'] = True
        
        updating_custom_state = 'custom_state' in vals
        updating_stage = 'stage_id' in vals
        
        result = super(ProjectTask, self).write(vals)
        
        if updating_custom_state and not updating_stage:
            for task in self:
                task._sync_stage_with_custom_state()
        
        elif updating_stage and not updating_custom_state:
            for task in self:
                task._sync_custom_state_from_stage()
        
        return result

    def _sync_custom_state_from_stage(self):
        """Synchronize custom_state from stage_id when stage is changed in UI"""
        self.ensure_one()
        
        if not self.stage_id:
            return
        
        stage_to_state = {
            'New': 'new',
            'In Progress': 'in_progress',
            'Changes Requested': 'change_requested',
            'Approved': 'approved',
            'Done': 'done',
            'Cancelled': 'cancelled',
        }
        
        stage_name = self.stage_id.name
        new_state = stage_to_state.get(stage_name)
        
        if new_state and self.custom_state != new_state:
            self.env.cr.execute(
                "UPDATE project_task SET custom_state = %s WHERE id = %s",
                (new_state, self.id)
            )
            self.invalidate_recordset(['custom_state'])