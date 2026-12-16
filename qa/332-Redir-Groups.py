from base import *

DIR    = "redir_groups"
TARGET = "/redir_groups_target"

# $1 is an unset group, $11 needs two digits, and $12 is past the last
# group of the pattern: unset and missing groups are replaced by nothing.
CONF = """
vserver!1!rule!3320!match = directory
vserver!1!rule!3320!match!directory = /%(DIR)s
vserver!1!rule!3320!handler = redir
vserver!1!rule!3320!handler!rewrite!1!show = 1
vserver!1!rule!3320!handler!rewrite!1!regex = ^/(x)?(y)/(.)(.)(.)(.)(.)(.)(.)(.)(.)$
vserver!1!rule!3320!handler!rewrite!1!substring = %(TARGET)s/-$1-$2-$11-$9-$12-
"""

class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name             = "Redir: regex group substitution"
        self.request          = "GET /%s/y/abcdefghi HTTP/1.0\r\n" % (DIR)
        self.expected_error   = 301
        self.expected_content = "%s/--y-i-g--\r\n" % (TARGET)
        self.conf             = CONF % (globals())

    def Prepare (self, www):
        self.Mkdir (www, DIR)
