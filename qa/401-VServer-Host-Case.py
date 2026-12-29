from base import *

DOMAIN   = "case401.test"
FILENAME = "test"
MAGIC1   = "Virtual server matched by nick: case401"
MAGIC2   = "Virtual server matched by domain list: case401"

CONF = """
vserver!4010!nick = %(DOMAIN)s
vserver!4010!document_root = %(d1)s
vserver!4010!rule!1!match = default
vserver!4010!rule!1!handler = file

vserver!4011!nick = list_%(DOMAIN)s
vserver!4011!document_root = %(d2)s
vserver!4011!match = wildcard
vserver!4011!match!domain!1 = exact.%(DOMAIN)s
vserver!4011!match!domain!2 = *.wild.%(DOMAIN)s
vserver!4011!rule!1!match = default
vserver!4011!rule!1!handler = file
"""

class TestEntry (TestBase):
    def __init__ (self, host, magic):
        TestBase.__init__ (self, __file__)
        self.request          = "GET /%s HTTP/1.0\r\n" % (FILENAME) +\
                                "Host: %s\r\n" % (host)
        self.expected_error   = 200
        self.expected_content = magic


class Test (TestCollection):
    def __init__ (self):
        TestCollection.__init__ (self, __file__)
        self.name = "Virtual server match: case-insensitive host"

    def JustBefore (self, www):
        self.Empty()

        # Host names are case-insensitive
        self.Add (TestEntry ("Case401.TEST", MAGIC1))
        self.Add (TestEntry ("EXACT.Case401.test", MAGIC2))
        self.Add (TestEntry ("Foo.Wild.CASE401.test", MAGIC2))

    def Prepare (self, www):
        d1 = self.Mkdir (www, "vserver_case401_1")
        d2 = self.Mkdir (www, "vserver_case401_2")

        self.WriteFile (d1, FILENAME, 0o444, MAGIC1)
        self.WriteFile (d2, FILENAME, 0o444, MAGIC2)

        vars = {'DOMAIN': DOMAIN, 'd1': d1, 'd2': d2}
        self.conf = CONF % (vars)
