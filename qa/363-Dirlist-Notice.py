from base import *

DIR    = "363_dirlist_notice"
THEME  = "363_dirlist_notice_theme"
NOTICE = "Notice_text_363_dirlist"

# The size of the last entry is rendered right before the footer.
# It must not show up in place of the notice.
SIZE   = 500

HEADER = "<html><body><pre id=\"h\">%notice%</pre>\n"
ENTRY  = "<p>%file_name% %size%</p>\n"
FOOTER = "<pre id=\"f\">%notice%</pre></body></html>\n"

CONF = """
vserver!1!rule!3630!match = directory
vserver!1!rule!3630!match!directory = /%s
vserver!1!rule!3630!handler = dirlist
vserver!1!rule!3630!handler!theme = %s
vserver!1!rule!3630!handler!size = 1
vserver!1!rule!3630!handler!date = 0
vserver!1!rule!3630!handler!notice_files = NOTICE
"""


class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name = "Dirlist notice file in header and footer"

        self.request           = "GET /%s/ HTTP/1.0\r\n" %(DIR)
        self.expected_error    = 200
        self.expected_content  = ['<pre id="h">%s\n</pre>' %(NOTICE),
                                  '<pre id="f">%s\n</pre>' %(NOTICE),
                                  "file363"]
        self.forbidden_content = ['<pre id="f"></pre>',
                                  '<pre id="f">%d</pre>' %(SIZE)]

    def Prepare (self, www):
        d = self.Mkdir (www, DIR)
        self.WriteFile (d, "NOTICE", 0o444, NOTICE + "\n")
        self.WriteFile (d, "file363", 0o444, "x" * SIZE)

        # Theme with %notice% in both the header and the footer
        t = self.Mkdir (www, THEME)
        self.WriteFile (t, "header.html", 0o444, HEADER)
        self.WriteFile (t, "entry.html",  0o444, ENTRY)
        self.WriteFile (t, "footer.html", 0o444, FOOTER)

        # The theme name is appended to the themes directory
        theme = "../" * 32 + os.path.abspath(t).lstrip("/")
        self.conf = CONF % (DIR, theme)
