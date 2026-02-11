from odoo import models, fields, api

class ResUsers(models.Model):
    _inherit = 'res.users'

    def name_search(self, name='', domain=None, operator='ilike', limit=100):
        """Override to include portal installer users in search"""
        if domain is None:
            domain = []
            
        # Include installer portal users when assigning tasks
        installer_partners = self.env['res.partner'].sudo().search([
            ('is_installer', '=', True)
        ])
        
        if installer_partners:
            installer_user_ids = self.env['res.users'].sudo().search([
                ('partner_id', 'in', installer_partners.ids)
            ]).ids
            
            if installer_user_ids:
                # Add OR condition to include installer users (both internal and portal)
                domain = ['|', ('id', 'in', installer_user_ids)] + domain

        return super(ResUsers, self).name_search(
            name=name, 
            domain=domain, 
            operator=operator, 
            limit=limit
        )

    @api.model
    def search_read(self, domain=None, fields=None, offset=0, limit=None, order=None):
        """Override to include portal installer users"""
        if domain is None:
            domain = []
        
        installer_partners = self.env['res.partner'].sudo().search([
            ('is_installer', '=', True)
        ])
        
        if installer_partners:
            installer_user_ids = self.env['res.users'].sudo().search([
                ('partner_id', 'in', installer_partners.ids)
            ]).ids
            
            if installer_user_ids:
                domain = ['|', ('id', 'in', installer_user_ids)] + domain
        
        return super(ResUsers, self).search_read(
            domain=domain, fields=fields, offset=offset, limit=limit, order=order
        )