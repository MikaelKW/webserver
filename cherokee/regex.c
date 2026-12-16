/* -*- Mode: C; tab-width: 8; indent-tabs-mode: t; c-basic-offset: 8 -*- */

/* Cherokee
 *
 * Authors:
 *      Alvaro Lopez Ortega <alvaro@alobbs.com>
 *
 * Copyright (C) 2001-2014 Alvaro Lopez Ortega
 *
 * This program is free software; you can redistribute it and/or
 * modify it under the terms of version 2 of the GNU General Public
 * License as published by the Free Software Foundation.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the Free Software
 * Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA
 * 02110-1301, USA.
 */

#include "common-internal.h"
#include "regex.h"
#include "avl.h"
#include "util.h"

#if defined(HAVE_PCRE2)
# define PCRE2_CODE_UNIT_WIDTH 8
# include <pcre2.h>
#elif defined(HAVE_PCRE)
# include <pcre.h>
#else
# include "pcre/pcre.h"
#endif

#define ENTRIES "regex"

struct cherokee_regex_table {
	cherokee_avl_t      cache;
	CHEROKEE_RWLOCK_T  (rwlock);
};


static void *
regex_compile (char *pattern)
{
#ifdef HAVE_PCRE2
	pcre2_code  *re;
	int          error_code;
	PCRE2_SIZE   error_offset;
	PCRE2_UCHAR  error_msg[256];

	re = pcre2_compile ((PCRE2_SPTR) pattern, PCRE2_ZERO_TERMINATED, 0,
	                    &error_code, &error_offset, NULL);
	if (re == NULL) {
		pcre2_get_error_message (error_code, error_msg, sizeof(error_msg));
		LOG_ERROR (CHEROKEE_ERROR_REGEX_COMPILATION, pattern, (char *) error_msg, (int) error_offset);
	}
#else
	pcre        *re;
	const char  *error_msg;
	int          error_offset;

	re = pcre_compile (pattern, 0, &error_msg, &error_offset, NULL);
	if (re == NULL) {
		LOG_ERROR (CHEROKEE_ERROR_REGEX_COMPILATION, pattern, error_msg, error_offset);
	}
#endif

	return re;
}


static void
regex_free (void *re)
{
#ifdef HAVE_PCRE2
	pcre2_code_free (re);
#else
	pcre_free (re);
#endif
}


int
cherokee_regex_exec (void       *re,
                     const char *subject,
                     cuint_t     subject_len,
                     cint_t      ovector[],
                     cint_t      ovecsize)
{
#ifdef HAVE_PCRE2
	int               rc;
	int               i;
	int               pairs;
	PCRE2_SIZE       *offsets;
	pcre2_match_data *match_data;

	/* pcre_exec() refuses a NULL subject, even if it is empty
	 */
	if (unlikely (subject == NULL)) {
		return PCRE2_ERROR_NULL;
	}

	/* pcre_exec() uses the first two thirds of ovector
	 */
	pairs = (ovector != NULL) ? (ovecsize / 3) : 0;

	match_data = pcre2_match_data_create ((pairs > 0) ? pairs : 1, NULL);
	if (unlikely (match_data == NULL)) {
		return PCRE2_ERROR_NOMEMORY;
	}

	rc = pcre2_match (re, (PCRE2_SPTR) subject, subject_len, 0, 0, match_data, NULL);

	/* Without room for offsets, pcre_exec() returns 0 on a match
	 */
	if ((rc > 0) && (pairs == 0)) {
		rc = 0;
	}

	/* Copy the offsets. A return value of 0 means they did not
	 * all fit: as many as fit are copied, as pcre_exec() does.
	 */
	if ((rc >= 0) && (pairs > 0)) {
		if ((rc > 0) && (rc < pairs)) {
			pairs = rc;
		}

		offsets = pcre2_get_ovector_pointer (match_data);
		for (i = 0; i < pairs * 2; i++) {
			if (offsets[i] == PCRE2_UNSET) {
				ovector[i] = -1;
			} else {
				ovector[i] = (cint_t) offsets[i];
			}
		}
	}

	pcre2_match_data_free (match_data);
	return rc;
#else
	return pcre_exec (re, NULL, subject, subject_len, 0, 0, ovector, ovecsize);
#endif
}


ret_t
cherokee_regex_table_new  (cherokee_regex_table_t **table)
{
	CHEROKEE_NEW_STRUCT (n, regex_table);

	/* Init
	 */
	CHEROKEE_RWLOCK_INIT (&n->rwlock, NULL);
	cherokee_avl_init (&n->cache);

	/* Return the new object
	 */
	*table = n;
	return ret_ok;
}


ret_t
cherokee_regex_table_free (cherokee_regex_table_t *table)
{
	CHEROKEE_RWLOCK_DESTROY (&table->rwlock);

	cherokee_avl_mrproper (AVL_GENERIC(&table->cache), regex_free);

	free(table);
	return ret_ok;
}


static ret_t
_add (cherokee_regex_table_t *table, char *pattern, void **regex)
{
	ret_t      ret;
	void      *tmp = NULL;

	/* It wasn't in the cache. Lets go to compile the pattern..
	 * First of all, we have to check again the table because another
	 * thread could create a new entry after the previous unlock.
	 */
	CHEROKEE_RWLOCK_WRITER (&table->rwlock);

	ret = cherokee_avl_get_ptr (&table->cache, pattern, &tmp);
	if ((tmp != NULL) && (ret == ret_ok)) {
		if (regex != NULL)
			*regex = tmp;

		CHEROKEE_RWLOCK_UNLOCK (&table->rwlock);
		return ret_ok;
	}

	tmp = regex_compile (pattern);
	if (tmp == NULL) {
		CHEROKEE_RWLOCK_UNLOCK (&table->rwlock);
		return ret_error;
	}

	cherokee_avl_add_ptr (&table->cache, pattern, tmp);
	CHEROKEE_RWLOCK_UNLOCK (&table->rwlock);

	if (regex != NULL)
		*regex = tmp;

	return ret_ok;
}


ret_t
cherokee_regex_table_get (cherokee_regex_table_t *table, char *pattern, void **regex)
{
	ret_t ret;

	/* Check if it is already in the cache
	 */
	CHEROKEE_RWLOCK_READER(&table->rwlock);
	ret = cherokee_avl_get_ptr (&table->cache, pattern, regex);
	CHEROKEE_RWLOCK_UNLOCK(&table->rwlock);
	if (ret == ret_ok)
		return ret_ok;

	/* It wasn't there; add a new entry
	 */
	return _add (table, pattern, regex);
}


ret_t
cherokee_regex_table_add (cherokee_regex_table_t *table, char *pattern)
{
	return _add (table, pattern, NULL);
}


/* RegEx lists
 */

static ret_t
configure_rewrite_entry (cherokee_list_t        *list,
			 cherokee_config_node_t *conf,
			 cherokee_regex_table_t *regexs)
{
	ret_t                   ret;
	cherokee_regex_entry_t *n;
	cherokee_buffer_t      *substring;
	cherokee_boolean_t      hidden     = true;
	void                   *re         = NULL;
	cherokee_buffer_t      *regex      = NULL;

	TRACE(ENTRIES, "Converting rewrite rule '%s'\n", conf->key.buf);

	/* Query conf
	 */
	cherokee_config_node_read_bool (conf, "show", &hidden);
	hidden = !hidden;

	ret = cherokee_config_node_read (conf, "regex", &regex);
	if (ret == ret_ok) {
		ret = cherokee_regex_table_get (regexs, regex->buf, (void **)&re);
		if (ret != ret_ok)
			return ret;
	}

	ret = cherokee_config_node_read (conf, "substring", &substring);
	if (ret != ret_ok)
		return ret;

	/* New RegEx
	 */
	n = (cherokee_regex_entry_t *) malloc(sizeof(cherokee_regex_entry_t));
	if (unlikely (n == NULL))
		return ret_nomem;

	INIT_LIST_HEAD (&n->listed);
	n->re         = re;
	n->hidden     = hidden;

	cherokee_buffer_init (&n->subs);
	cherokee_buffer_add_buffer (&n->subs, substring);

	/* Add the list
	 */
	cherokee_list_add_tail (&n->listed, list);
	return ret_ok;
}


ret_t
cherokee_regex_list_configure (cherokee_list_t        *list,
                               cherokee_config_node_t *conf,
                               cherokee_regex_table_t *regexs)
{
	ret_t            ret;
	cherokee_list_t *i;

	cherokee_config_node_foreach (i, conf) {
		ret = configure_rewrite_entry (list, CONFIG_NODE(i), regexs);
		if (ret != ret_ok)
			return ret;
	}

	return ret_ok;
}


ret_t
cherokee_regex_list_mrproper (cherokee_list_t *list)
{
	cherokee_list_t *i, *tmp;

	list_for_each_safe (i, tmp, list) {
		cherokee_regex_entry_t *n = REGEX_ENTRY(i);

		cherokee_buffer_mrproper (&n->subs);
		free (i);
	}

	return ret_ok;
}


ret_t
cherokee_regex_substitute (cherokee_buffer_t *regex_str,
                           cherokee_buffer_t *source,
                           cherokee_buffer_t *target,
                           cint_t             ovector[],
                           cint_t             stringcount,
                           char               dollar_char)
{
	char               *s;
	char                num;
	cint_t              len;
	const char         *nul;
	cherokee_boolean_t  dollar    = false;
	const char         *substring = NULL;

	for (s = regex_str->buf; *s != '\0'; s++) {
		if (! dollar) {
			if (*s == dollar_char)
				dollar = true;
			else
				cherokee_buffer_add_char (target, *s);
			continue;
		}

		/* Convert the $<num>. Limit 99.
		 */
		if ((*s >= '0') && (*s <= '9')) {
			num = *s - '0';
			if ((s[1] >= '0') && (s[1] <= '9')) {
				s++;
				num = (num * 10) + (*s - '0');
			}
		} else {
			/* Add the characters if it wasn't a number
			 */
			cherokee_buffer_add_char (target, dollar_char);
			cherokee_buffer_add_char (target, *s);

			dollar = false;
			continue;
		}

		/* Perform the actually substitution
		 */
		dollar = false;

		if ((num >= stringcount) || (ovector[num * 2] < 0)) {
			continue;
		}

		len = ovector[num * 2 + 1] - ovector[num * 2];
		if (len <= 0) {
			continue;
		}

		substring = source->buf + ovector[num * 2];

		/* Stop at the first NUL byte, as earlier versions did
		 */
		nul = memchr (substring, '\0', len);
		if (nul != NULL) {
			len = nul - substring;
		}

		cherokee_buffer_add (target, substring, len);
	}

	return ret_ok;
}
