# CTK: Cherokee Toolkit
#
# Python 2 and Python 3 compatibility helpers.
#
# This program is free software; you can redistribute it and/or
# modify it under the terms of version 2 of the GNU General Public
# License as published by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the Free Software
# Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA
# 02110-1301, USA.
#

"""
Python 2 and 3 compatibility.

On Python 2 text is handled as UTF-8 encoded 'str' objects. On Python 3
it is handled as 'str' (Unicode) objects, which are encoded as UTF-8
where they leave the process (sockets, files, hashes) and decoded where
they enter it. The 'surrogateescape' error handler keeps bytes that are
not valid UTF-8 unchanged through a decode and encode.
"""

import sys

PY3 = sys.version_info[0] >= 3

if PY3:
    # Classes that CTK.publish() instances once. On Python 2 these are the
    # classic classes; new-style classes are called as functions.
    class_types  = (type,)
    string_types = (str,)

    import builtins
    import socketserver
    import http.cookies as cookies
    import http.client as httplib
    import urllib.request as urllib_request
    from urllib.parse import urlsplit, quote, unquote, urlencode, parse_qs

    def to_bytes (s):
        """Text to UTF-8 bytes. Bytes are returned unchanged."""
        if isinstance (s, str):
            return s.encode ('utf-8', 'surrogateescape')
        return s

    def to_str (s):
        """UTF-8 bytes to text. Text is returned unchanged."""
        if isinstance (s, bytes):
            return s.decode ('utf-8', 'surrogateescape')
        return s

    def unquote_str (s):
        """Percent-decode a string, the result being native text."""
        return unquote (s, 'utf-8', 'surrogateescape')

    def parse_qs_str (s, keep_blank_values=0):
        return parse_qs (to_str(s), keep_blank_values,
                         encoding='utf-8', errors='surrogateescape')

else:
    import types
    class_types  = (types.ClassType,)
    string_types = (str, unicode)

    import __builtin__ as builtins
    import SocketServer as socketserver
    import Cookie as cookies
    import httplib
    import urllib2 as urllib_request
    from urlparse import urlsplit, parse_qs
    from urllib import quote, unquote, urlencode

    def to_bytes (s):
        if isinstance (s, unicode):
            return s.encode ('utf-8')
        return s

    def to_str (s):
        if isinstance (s, unicode):
            return s.encode ('utf-8')
        return s

    unquote_str = unquote

    def parse_qs_str (s, keep_blank_values=0):
        return parse_qs (s, keep_blank_values)


if PY3:
    def cmp (a, b):
        """Python 2's cmp() for the values CTK compares: objects with a
        __cmp__() method, strings, numbers and None, which sorts first."""
        if hasattr (a, '__cmp__'):
            return a.__cmp__ (b)
        if a is None or b is None:
            return (a is not None) - (b is not None)
        return (a > b) - (a < b)

    def sort_cmp (items, func):
        """Sort a list in place with a cmp-style comparison function"""
        from functools import cmp_to_key
        items.sort (key=cmp_to_key(func))

    def open_text (path, mode='r'):
        """Open a text file: UTF-8, without newline translation"""
        return open (path, mode, encoding='utf-8', errors='surrogateescape',
                     newline='')

    def load_source (name, path):
        """imp.load_source(), which Python 3.12 removed"""
        import importlib.machinery
        loader = importlib.machinery.SourceFileLoader (name, path)
        return _load_with (loader, name, path)

    def load_compiled (name, path):
        """imp.load_compiled(), which Python 3.12 removed"""
        import importlib.machinery
        loader = importlib.machinery.SourcelessFileLoader (name, path)
        return _load_with (loader, name, path)

    def _load_with (loader, name, path):
        import importlib.util
        spec   = importlib.util.spec_from_file_location (name, path, loader=loader)
        module = importlib.util.module_from_spec (spec)
        sys.modules[name] = module
        try:
            loader.exec_module (module)
        except:
            del sys.modules[name]
            raise
        return module
else:
    cmp = cmp

    def sort_cmp (items, func):
        items.sort (func)

    open_text = open

    import imp
    load_source   = imp.load_source
    load_compiled = imp.load_compiled


def escape_html (s, quote=False):
    """Replace the characters '&', '<' and '>' with HTML entities, and
    '"' as well if quote is true; as the cgi.escape() function, which
    Python 3.8 removed, did."""
    s = s.replace ("&", "&amp;")
    s = s.replace ("<", "&lt;")
    s = s.replace (">", "&gt;")
    if quote:
        s = s.replace ('"', "&quot;")
    return s
