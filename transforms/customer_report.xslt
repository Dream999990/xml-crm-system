<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="1.0"
                xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
                xmlns:crm="https://example.edu/crm">
  <xsl:output method="html" indent="yes" encoding="UTF-8"/>
  <xsl:template match="/crm:crmData">
    <html>
      <head>
        <title>CRM Customer Report</title>
        <style>
          body { font-family: Arial, sans-serif; margin: 32px; color: #17202a; }
          table { border-collapse: collapse; width: 100%; }
          th, td { border: 1px solid #ccd1d1; padding: 8px; text-align: left; }
          th { background: #1f618d; color: white; }
          .active { color: #117a65; font-weight: bold; }
          .lead { color: #b7950b; font-weight: bold; }
          .inactive { color: #922b21; font-weight: bold; }
        </style>
      </head>
      <body>
        <h1>CRM Customer Report</h1>
        <p>Total customers: <xsl:value-of select="count(crm:customers/crm:customer)"/></p>
        <p>Open support tickets: <xsl:value-of select="count(crm:customers/crm:customer/crm:supportTickets/crm:ticket[@status!='closed'])"/></p>
        <table>
          <tr>
            <th>ID</th><th>Company</th><th>Status</th><th>Industry</th><th>Manager</th><th>Opportunity Value</th>
          </tr>
          <xsl:for-each select="crm:customers/crm:customer">
            <xsl:sort select="crm:companyName"/>
            <tr>
              <td><xsl:value-of select="@id"/></td>
              <td><xsl:value-of select="crm:companyName"/></td>
              <td><span class="{@status}"><xsl:value-of select="@status"/></span></td>
              <td><xsl:value-of select="crm:industry"/></td>
              <td><xsl:value-of select="/crm:crmData/crm:employees/crm:employee[@id=current()/crm:accountManager/@ref]/crm:name"/></td>
              <td><xsl:value-of select="sum(crm:opportunities/crm:opportunity/@value)"/> USD</td>
            </tr>
          </xsl:for-each>
        </table>
      </body>
    </html>
  </xsl:template>
</xsl:stylesheet>
