from odoo import http, _
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager
from odoo.addons.sale.controllers.portal import CustomerPortal as SaleCustomerPortal
from odoo.exceptions import AccessError, MissingError


class InstallerPortal(SaleCustomerPortal):

    # def _prepare_home_portal_values(self, counters):
    #     """Add installer-specific counts and quotation counts to the portal home page"""
    #     values = super()._prepare_home_portal_values(counters)
        
    #     partner = request.env.user.partner_id
        
    #     if partner.is_installer:
    #         if 'task_count' in counters:
    #             values['task_count'] = request.env['project.task'].search_count(
    #                 self._get_installer_task_domain()
    #             )
        
    #     if 'quotation_count' in counters:
    #         SaleOrder = request.env['sale.order']
    #         values['quotation_count'] = SaleOrder.search_count([
    #             ('message_partner_ids', 'child_of', [partner.commercial_partner_id.id]),
    #             ('state', 'in', ['draft', 'sent'])
    #         ])
        
    #     return values


    # Return domain to fetch visible tasks assigned to the current installer
    def _get_installer_task_domain(self):
        """Get domain for installer's tasks"""
        return [
            ('user_ids', 'in', [request.env.user.id]),
            ('display_in_project', '=', True)
        ]

    @http.route(['/my/quotes', '/my/quotes/page/<int:page>'], type='http', auth="user", website=True)
    def portal_my_quotes(self, page=1, date_begin=None, date_end=None, sortby=None, **kw):
        """Display customer quotations"""
        values = self._prepare_portal_layout_values()
        partner = request.env.user.partner_id
        SaleOrder = request.env['sale.order']

        domain = [
            ('message_partner_ids', 'child_of', [partner.commercial_partner_id.id]),
            ('state', 'in', ['draft', 'sent'])
        ]

        searchbar_sortings = {
            'date': {'label': _('Order Date'), 'order': 'date_order desc'},
            'name': {'label': _('Reference'), 'order': 'name'},
            'stage': {'label': _('Stage'), 'order': 'state'},
        }
        
        if not sortby:
            sortby = 'date'
        sort_order = searchbar_sortings[sortby]['order']

        quotation_count = SaleOrder.search_count(domain)
        
        pager = portal_pager(
            url="/my/quotes",
            url_args={'sortby': sortby},
            total=quotation_count,
            page=page,
            step=self._items_per_page
        )

        quotations = SaleOrder.search(
            domain, 
            order=sort_order, 
            limit=self._items_per_page, 
            offset=pager['offset']
        )

        values.update({
            'quotations': quotations,
            'page_name': 'quote',
            'pager': pager,
            'default_url': '/my/quotes',
            'searchbar_sortings': searchbar_sortings,
            'sortby': sortby,
        })

        return request.render("installer_portal.portal_my_quotes", values)













    @http.route(['/my/orders/<int:order_id>'], type='http', auth="public", website=True)
    def portal_order_page(self, order_id, report_type=None, access_token=None, message=False, download=False, **kw):
        """Override to use installer report when generating PDF"""
        import logging
        _logger = logging.getLogger(__name__)
        
        try:
            order_sudo = self._document_check_access('sale.order', order_id, access_token=access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')

        # Check if this is an installer with markup
        is_installer = hasattr(order_sudo.partner_id, 'is_installer') and order_sudo.partner_id.is_installer
        has_markup = order_sudo.installer_markup_value and order_sudo.installer_markup_value > 0
        
        _logger.info(f"Order {order_id}, Installer: {is_installer}, Markup: {has_markup}, Report Type: {report_type}")
        
        # If requesting PDF and order has installer markup, use custom report
        if report_type == 'pdf' and is_installer and has_markup:
            try:
                _logger.info(f"Generating INSTALLER PDF - Order: {order_sudo.name}, Markup: {order_sudo.installer_markup_value}%")
                
                report = request.env['ir.actions.report'].sudo()
                
                pdf_content, _ = report._render_qweb_pdf(
                    'installer_portal.report_saleorder_document_installer',
                    res_ids=order_sudo.ids,
                    data={'docs': order_sudo}
                )
                
                pdfhttpheaders = [
                    ('Content-Type', 'application/pdf'),
                    ('Content-Length', len(pdf_content)),
                ]
                
                if download:
                    pdfhttpheaders.append(('Content-Disposition', f'attachment; filename="Quotation_{order_sudo.name}.pdf"'))
                else:
                    pdfhttpheaders.append(('Content-Disposition', f'inline; filename="Quotation_{order_sudo.name}.pdf"'))
                
                _logger.info(f"Successfully generated installer PDF, size: {len(pdf_content)} bytes")
                return request.make_response(pdf_content, headers=pdfhttpheaders)
                
            except Exception as e:
                _logger.error(f"Error generating installer PDF: {e}", exc_info=True)
        
        return super().portal_order_page(
            order_id, 
            report_type=report_type, 
            access_token=access_token, 
            message=message, 
            download=download, 
            **kw
        )







    @http.route(['/my/installer/dashboard'], type='http', auth="user", website=True)
    def installer_dashboard(self, **kw):
        """Custom dashboard for installers"""
        partner = request.env.user.partner_id
        
        if not partner.is_installer:
            return request.redirect('/my')
        
        Task = request.env['project.task'].sudo()
        domain = [
            ('user_ids', 'in', [request.env.user.id]),
            ('display_in_project', '=', True)
        ]
        
        task_count = Task.search_count(domain)
        pending_count = Task.search_count(domain + [('custom_state', 'in', ['new', 'in_progress'])])
        completed_count = Task.search_count(domain + [('custom_state', '=', 'done')])
        approved_count = Task.search_count(domain + [('custom_state', '=', 'approved')])
        recent_tasks = Task.search(domain, order='create_date desc', limit=5)
        
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'installer_dashboard',
            'partner': partner,
            'task_count': task_count,
            'pending_count': pending_count,
            'completed_count': completed_count,
            'approved_count': approved_count,
            'recent_tasks': recent_tasks,
        })
        
        return request.render("installer_portal.installer_dashboard_template", values)

    @http.route(['/my/tasks', '/my/tasks/page/<int:page>'], type='http', auth="user", website=True)
    def portal_my_tasks(self, page=1, date_begin=None, date_end=None, sortby=None, filterby=None, **kw):
        """List installer's tasks"""
        partner = request.env.user.partner_id
        
        if not partner.is_installer:
            return request.redirect('/my')
        
        Task = request.env['project.task'].sudo()
        domain = [
            ('user_ids', 'in', [request.env.user.id]),
            ('display_in_project', '=', True)
        ]
        
        searchbar_sortings = {
            'date': {'label': _('Newest'), 'order': 'create_date desc'},
            'name': {'label': _('Name'), 'order': 'name'},
            'state': {'label': _('Status'), 'order': 'custom_state'},
            'deadline': {'label': _('Deadline'), 'order': 'date_deadline'},
        }
        
        searchbar_filters = {
            'all': {'label': _('All'), 'domain': []},
            'new': {'label': _('New'), 'domain': [('custom_state', '=', 'new')]},
            'in_progress': {'label': _('In Progress'), 'domain': [('custom_state', '=', 'in_progress')]},
            'approved': {'label': _('Approved'), 'domain': [('custom_state', '=', 'approved')]},
            'done': {'label': _('Done'), 'domain': [('custom_state', '=', 'done')]},
        }
        
        if not sortby:
            sortby = 'date'
        if not filterby:
            filterby = 'all'
        
        order = searchbar_sortings[sortby]['order']
        domain += searchbar_filters[filterby]['domain']
        
        task_count = Task.search_count(domain)
        
        pager = portal_pager(
            url="/my/tasks",
            url_args={'sortby': sortby, 'filterby': filterby},
            total=task_count,
            page=page,
            step=self._items_per_page
        )
        
        tasks = Task.search(domain, order=order, limit=self._items_per_page, offset=pager['offset'])
        
        values = self._prepare_portal_layout_values()
        values.update({
            'tasks': tasks,
            'page_name': 'task',
            'pager': pager,
            'default_url': '/my/tasks',
            'searchbar_sortings': searchbar_sortings,
            'searchbar_filters': searchbar_filters,
            'sortby': sortby,
            'filterby': filterby,
        })
        
        return request.render("installer_portal.portal_my_tasks", values)

    @http.route(['/my/task/<int:task_id>'], type='http', auth="user", website=True)
    def portal_my_task(self, task_id, access_token=None, **kw):
        """View and edit a specific task"""
        try:
            task_sudo = request.env['project.task'].sudo().browse(task_id)
            
            if request.env.user.id not in task_sudo.user_ids.ids or not task_sudo.display_in_project:
                return request.redirect('/my/tasks')
                
        except (AccessError, MissingError):
            return request.redirect('/my')
        
        values = self._prepare_portal_layout_values()
        values.update({
            'task': task_sudo,
            'page_name': 'task',
        })
        
        return request.render("installer_portal.portal_my_task", values)

    @http.route(['/my/task/<int:task_id>/update_state'], type='http', auth="user", website=True, methods=['POST'], csrf=True)
    def portal_task_update_state(self, task_id, action, **kw):
        """Update task state"""
        try:
            task = request.env['project.task'].sudo().browse(task_id)
            
            if request.env.user.id not in task.user_ids.ids or not task.display_in_project:
                return request.redirect('/my/tasks')
        
            if hasattr(task, f'action_{action}'):
                getattr(task, f'action_{action}')()
            
        except Exception as e:
            pass
        
        return request.redirect('/my/task/%s' % task_id)

@http.route('/my/orders/markup', type='http', auth='user', website=True, methods=['POST'], csrf=True)
def update_markup(self, order_id=None, installer_markup_value=0, **kw): # Change markup_value to installer_markup_value
    """Update installer markup on sale order"""
    try:
        order = request.env['sale.order'].sudo().browse(int(order_id))
        
        partner = request.env.user.partner_id
        is_installer = hasattr(partner, 'is_installer') and partner.is_installer
        
        if order.partner_id.commercial_partner_id != partner.commercial_partner_id and not is_installer:
            return request.redirect('/my')
        
        order.write({
            'installer_markup_value': float(installer_markup_value)
        })
        
        
    except Exception as e:
        import logging
        _logger = logging.getLogger(__name__)
        _logger.error(f"Error updating markup: {e}")
    
    return request.redirect(f'/my/orders/{order_id}')