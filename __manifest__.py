{
    "name": "Installer Portal",
    "summary": """
         Custom Installer Portal is a secure website made just for installers and field technicians.
         It gives them one easy place to find everything they need to do their job—like setup instructions, software downloads, assigned jobs, and help when they need it. 
         By putting all these tools and resources in one spot and showing only what each person needs to see, the portal saves time, reduces confusion, and makes installations smoother and more efficient.
    """,
    "category": "Installer Portal",
    "version": "19.0.1.0.0",
    "sequence": 10,
    "author": "kushagnee mohanta <odiware dev>",
    "license": "Other proprietary",
    "website": "",
    "description": """
         Custom Installer Portal is a secure website made just for installers and field technicians.
         It gives them one easy place to find everything they need to do their job—like setup instructions, software downloads, assigned jobs, and help when they need it. 
         By putting all these tools and resources in one spot and showing only what each person needs to see, the portal saves time, reduces confusion, and makes installations smoother and more efficient.
    """,
    "depends": [
        'base',
        'project',
        'project_enterprise',
        'sale_management',
        'portal',
        'stock',
        'account',
        'website_sale',
    ],
    
    "data": [
        'security/ir_rule.xml',
        'security/ir.model.access.csv',

        'views/res_partner.xml',
        'views/project_task_views.xml',
        'views/dashboard.xml',
        'views/portal_task.xml',
        'views/portal_quotes.xml',
        'views/sale_order_report.xml',
        



        'views/menu.xml',

        
    ],
    "assets": {
        "web.assets_backend": [
            'installer_portal/static/src/js/installer_dashboard.js',
            'installer_portal/static/src/xml/installer_dashboard.xml',
            'installer_portal/static/src/css/installer_dashboard.css',
          
            
        ],

        "web.assets_frontend": [
        #    'installer_portal/static/src/js/installer_dashboard.js',
            # 'installer_portal/static/src/xml/installer_dashboard.xml',
            'installer_portal/static/src/css/installer_dashboard.css',
            'installer_portal/static/src/css/portal_task.css',
        ],
    },
    
    "application": True,
    "installable": True,
    "auto_install": False,
}
