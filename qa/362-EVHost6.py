from base import *

MAGIC  = '<a href="http://www.alobbs.com">Alvaro</a> tests QA #362.'
DOMAIN = '362-qa.www.example.com'

CONF = """
vserver!3620!nick = test0362
vserver!3620!match = rehost
vserver!3620!match!regex!1 = ^362-qa
vserver!3620!document_root = %s
vserver!3620!evhost = evhost
vserver!3620!evhost!tpl_document_root = %s/${root_domain}/${tld}/${domain_no_tld}/${subdomain1}/${subdomain2}
vserver!3620!rule!1!match = default
vserver!3620!rule!1!handler = file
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
        d1 = self.Mkdir (www, "test_362_general")
        ev = self.Mkdir (www, "test_362_evhost")
        d2 = self.Mkdir (ev,  "%s/example/com/362-qa.www.example/www/362-qa"%(ev))

        self.WriteFile (d2, "file", 0o444, MAGIC)
        self.conf = CONF % (d1, ev)
