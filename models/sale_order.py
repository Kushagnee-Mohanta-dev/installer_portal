from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    installer_markup_value = fields.Float(
        string="Installer Markup %",
        help="Markup percentage for installer (only visible in PDF reports, not stored in prices)"
    )
    
    installer_markup_amount = fields.Monetary(
        string="Markup Amount",
        compute='_compute_installer_markup',
        currency_field='currency_id',
        store=True,
        help="Calculated markup amount based on percentage"
    )
    
    amount_total_with_markup = fields.Monetary(
        string="Total with Markup",
        compute='_compute_installer_markup',
        currency_field='currency_id',
        store=True,
        help="Total amount including installer markup"
    )

    @api.depends('installer_markup_value', 'amount_untaxed', 'amount_total', 'amount_tax')
    def _compute_installer_markup(self):
        """
        Calculate markup amounts for display in PDF only.
        This DOES NOT modify actual sale prices - it's for presentation only.
        """
        for order in self:
            if order.installer_markup_value and order.installer_markup_value > 0:
                # Calculate markup on the total amount
                markup_percentage = order.installer_markup_value / 100.0
                
                # Markup amount is the percentage of the total
                order.installer_markup_amount = order.amount_total * markup_percentage
                order.amount_total_with_markup = order.amount_total + order.installer_markup_amount
            else:
                order.installer_markup_amount = 0.0
                order.amount_total_with_markup = order.amount_total

    def _get_report_base_filename(self):
        """Override to use installer filename"""
        self.ensure_one()
        if self.partner_id.is_installer and self.installer_markup_value > 0:
            return f'Quotation - {self.name}'
        return super()._get_report_base_filename()

    def get_portal_url(self, suffix=None, report_type=None, download=None, query_string=None, anchor=None):
        """Override to log PDF requests"""
        url = super().get_portal_url(
            suffix=suffix,
            report_type=report_type,
            download=download,
            query_string=query_string,
            anchor=anchor
        )
        
        if report_type == 'pdf' and self.partner_id.is_installer and self.installer_markup_value > 0:
            import logging
            _logger = logging.getLogger(__name__)
            _logger.info(f"Portal URL for installer PDF: {url}")
        
        return url









class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'
    
    def _get_display_price_with_markup(self):
        """
        Calculate display price including markup for PDF reports.
        This is ONLY for display - actual prices remain unchanged.
        """
        self.ensure_one()
        if self.order_id.installer_markup_value and self.order_id.installer_markup_value > 0:
            markup_multiplier = 1 + (self.order_id.installer_markup_value / 100.0)
            return self.price_unit * markup_multiplier
        return self.price_unit
    
    def _get_display_subtotal_with_markup(self):
        """
        Calculate display subtotal including markup for PDF reports.
        This is ONLY for display - actual prices remain unchanged.
        """
        self.ensure_one()
        if self.order_id.installer_markup_value and self.order_id.installer_markup_value > 0:
            markup_multiplier = 1 + (self.order_id.installer_markup_value / 100.0)
            return self.price_subtotal * markup_multiplier
        return self.price_subtotal