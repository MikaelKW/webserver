from base import *

MAGIC  = '<a href="http://www.alobbs.com">Alvaro</a> tests QA #902.'
DOMAIN = '902-qa.www.example.com'

CONF = """
vserver!9020!nick = test0902
vserver!9020!match = rehost
vserver!9020!match!regex!1 = ^902-qa
vserver!9020!document_root = %s
vserver!9020!evhost = evhost
vserver!9020!evhost!tpl_document_root = %s/${root_domain}/${tld}/${domain_no_tld}/${subdomain1}/${subdomain2}
vserver!9020!rule!1!match = default
vserver!9020!rule!1!handler = file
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
        d1 = self.Mkdir (www, "test_902_general")
        ev = self.Mkdir (www, "test_902_evhost")
        d2 = self.Mkdir (ev,  "%s/example/com/902-qa.www.example/www/902-qa"%(ev))

        self.WriteFile (d2, "file", 0o444, MAGIC)
        self.conf = CONF % (d1, ev)
