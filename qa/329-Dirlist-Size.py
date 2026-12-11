from base import *

DIR   = "329_dirlist_size"
THEME = "329_dirlist_size_theme"

# File size -> expected (%size%, %size_unit%)
FILES = [(500,     "500", ""),
         (1500,    "1.5", "K"),
         (15000,   "15",  "K"),
         (2097152, "2.0", "M")]

HEADER = "<html><body>\n"
ENTRY  = "<p>%file_name% [%size%|%size_unit%]</p>\n"
FOOTER = "</body></html>\n"

CONF = """
vserver!1!rule!3290!match = directory
vserver!1!rule!3290!match!directory = /%s
vserver!1!rule!3290!handler = dirlist
vserver!1!rule!3290!handler!theme = %s
vserver!1!rule!3290!handler!size = 1
vserver!1!rule!3290!handler!date = 0
"""


class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name = "Dirlist file size and unit"

        self.request          = "GET /%s/ HTTP/1.0\r\n" %(DIR)
        self.expected_error   = 200
        self.expected_content = ["file329_%d [%s|%s]" %(s, n, u)
                                 for (s, n, u) in FILES]

    def Prepare (self, www):
        d = self.Mkdir (www, DIR)
        for (s, n, u) in FILES:
            self.WriteFile (d, "file329_%d" %(s), 0o444, "x" * s)

        t = self.Mkdir (www, THEME)
        self.WriteFile (t, "header.html", 0o444, HEADER)
        self.WriteFile (t, "entry.html",  0o444, ENTRY)
        self.WriteFile (t, "footer.html", 0o444, FOOTER)

        # The theme name is appended to the themes directory
        theme = "../" * 32 + os.path.abspath(t).lstrip("/")
        self.conf = CONF % (DIR, theme)
