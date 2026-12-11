from base import *

MAGIC  = '<a href="http://www.alobbs.com">Alvaro</a> tests QA #326.'
DOMAIN = '326-qa.www.example.com'

CONF = """
vserver!3260!nick = test0326
vserver!3260!match = rehost
vserver!3260!match!regex!1 = ^326-qa
vserver!3260!document_root = %s
vserver!3260!evhost = evhost
vserver!3260!evhost!tpl_document_root = %s/${root_domain}/${tld}/${domain_no_tld}/${subdomain1}/${subdomain2}
vserver!3260!rule!1!match = default
vserver!3260!rule!1!handler = file
"""

class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name             = "EVHost: host name variables"
        self.request          = "GET /file HTTP/1.1\r\n" +\
                                "Connection: Close\r\n" + \
                                "Host: %s\r\n" %(DOMAIN)
        self.expected_error   = 200
        self.expected_content = MAGIC

    def Prepare (self, www):
        d1 = self.Mkdir (www, "test_326_general")
        ev = self.Mkdir (www, "test_326_evhost")
        d2 = self.Mkdir (ev,  "%s/example/com/326-qa.www.example/www/326-qa"%(ev))

        self.WriteFile (d2, "file", 0o444, MAGIC)
        self.conf = CONF % (d1, ev)
