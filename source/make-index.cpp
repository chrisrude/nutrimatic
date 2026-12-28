#include "index.h"
#include "fold-table.h"

#include <algorithm>
#include <string>
#include <vector>

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

using namespace std;

static const size_t CHAINS_PER_FILE = 1000000;
static const size_t MAX_LINE_LENGTH = 65536;
static const size_t HISTORY_WINDOW_SIZE = 40;
static const size_t TITLE_MULTIPLIER = 10;

static void do_buffer(char *text, int *len, std::vector<string>* out) {
  out->push_back(std::string(text, *len));
  char* space = (char*) memchr(text, ' ', *len);
  if (space == NULL) space = text + *len - 1;
  *len -= space + 1 - text;
  memmove(text, space + 1, *len);
}

static void do_line(char const* line, std::vector<string>* out) {
  char buf[HISTORY_WINDOW_SIZE];
  int buflen = 0;

  for (; *line != '\0'; ++line) {
    if (buflen == sizeof(buf)) do_buffer(buf, &buflen, out);

    if (isalnum(*line)) {
      buf[buflen++] = tolower(*line);
    } else if (*line != '\'' && buflen > 0 && buf[buflen - 1] != ' ') {
      buf[buflen++] = ' ';
    }
  }

  while (buflen > 0) do_buffer(buf, &buflen, out);
}

// --fold: letters folded to ASCII, by fold-table.h (see make-fold-table.py),
// so that "Beyonc\xc3\xa9" is "beyonce" rather than "beyonc". The result is
// do_line's for the folded text, with the same 40-byte window, whatever the
// locale. Invalid UTF-8 is a separator.

static void put_folded(char c, char* buf, int* buflen,
                       std::vector<string>* out) {
  if (*buflen == HISTORY_WINDOW_SIZE) do_buffer(buf, buflen, out);
  if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) {
    buf[(*buflen)++] = c;
  } else if (c >= 'A' && c <= 'Z') {
    buf[(*buflen)++] = c - 'A' + 'a';
  } else if (c != '\'' && *buflen > 0 && buf[*buflen - 1] != ' ') {
    buf[(*buflen)++] = ' ';
  }
}

// The code point at s[*i] (advancing *i past it), or -1 for invalid UTF-8,
// which skips only the longest valid start of a sequence, as U+FFFD
// replacement does (Unicode, section 3.9).
static long next_code_point(unsigned char const* s, size_t len, size_t* i) {
  unsigned char b = s[(*i)++];
  if (b < 0x80) return b;
  int more;
  long cp;
  unsigned char lo = 0x80, hi = 0xBF;
  if (b >= 0xC2 && b <= 0xDF) {
    more = 1; cp = b & 0x1F;
  } else if (b >= 0xE0 && b <= 0xEF) {
    more = 2; cp = b & 0x0F;
    if (b == 0xE0) lo = 0xA0;
    if (b == 0xED) hi = 0x9F;
  } else if (b >= 0xF0 && b <= 0xF4) {
    more = 3; cp = b & 0x07;
    if (b == 0xF0) lo = 0x90;
    if (b == 0xF4) hi = 0x8F;
  } else {
    return -1;
  }
  for (; more > 0; --more, lo = 0x80, hi = 0xBF) {
    if (*i >= len || s[*i] < lo || s[*i] > hi) return -1;
    cp = (cp << 6) | (s[(*i)++] & 0x3F);
  }
  return cp;
}

static char const* fold_code_point(long cp) {
  size_t lo = 0, hi = sizeof(FOLD_TABLE) / sizeof(FOLD_TABLE[0]);
  while (lo < hi) {
    size_t mid = (lo + hi) / 2;
    if (cp < (long) FOLD_TABLE[mid].first) hi = mid;
    else if (cp > (long) FOLD_TABLE[mid].last) lo = mid + 1;
    else return FOLD_TABLE[mid].text;
  }
  return " ";
}

static void do_folded_line(char const* line, size_t len,
                           std::vector<string>* out) {
  char buf[HISTORY_WINDOW_SIZE];
  int buflen = 0;
  unsigned char const* s = (unsigned char const*) line;

  for (size_t i = 0; i < len;) {
    long cp = next_code_point(s, len, &i);
    if (cp >= 0 && cp < 0x80) {
      put_folded((char) cp, buf, &buflen, out);
    } else {
      char const* text = cp < 0 ? " " : fold_code_point(cp);
      for (; *text != '\0'; ++text) put_folded(*text, buf, &buflen, out);
    }
  }

  while (buflen > 0) do_buffer(buf, &buflen, out);
}

static void write_index(char const* prefix, int num,
                        std::vector<string>* chains) {
  size_t buf_len = strlen(prefix) + 32;
  char filename[buf_len];
  snprintf(filename, buf_len, "%s.%05d.index", prefix, num);
  FILE *fp = fopen(filename, "w");
  if (fp == NULL) {
    fprintf(stderr, "error: can't open \"%s\"\n", filename);
    exit(1);
  }

  IndexWriter writer(fp);
  sort(chains->begin(), chains->end());
  for (size_t i = 0; i < chains->size(); ++i) {
    int same = 0;
    if (i > 0) {
      int len = min((*chains)[i - 1].size(), (*chains)[i].size());
      while (same < len && (*chains)[i - 1][same] == (*chains)[i][same]) ++same;
    }
    writer.next((*chains)[i].c_str(), same, 1);
  }

  writer.next(NULL, 0, 0);
  chains->clear();
  fclose(fp);
}

int main(int argc, char* argv[]) {
  bool fold = argc == 3 && !strcmp(argv[1], "--fold");
  if (argc != 2 + fold || argv[1 + fold][0] == '-') {
    fprintf(stderr, "usage: %s [--fold] outfileprefix < textfile.txt\n",
            argv[0]);
    return 2;
  }
  char const* prefix = argv[1 + fold];

  int filecount = 0;
  char buf[MAX_LINE_LENGTH];
  char* folded = NULL;  // --fold reads each line whole, of any length
  size_t folded_size = 0;
  ssize_t folded_len = 0;
  std::vector<string> chains;
  bool next_line_is_title = false;
  while (fold ? (folded_len = getline(&folded, &folded_size, stdin)) >= 0
              : fgets(buf, sizeof(buf), stdin) != NULL) {
    char const* line = fold ? folded : buf;
    size_t len = fold ? folded_len : 0;
    // Handle both output from remove-markup (with BEGIN ARTICLE: and
    // END ARTICLE: lines) and WikiExtractor.py (with <doc ...> and </doc>).
    if (!strncmp(line, "BEGIN ARTICLE:", 14)) {
      for (size_t i = 0; i < TITLE_MULTIPLIER; ++i) {
        if (fold) do_folded_line(line + 14, len - 14, &chains);
        else do_line(line + 14, &chains);
      }
    } else if (!strncmp(line, "<doc ", 5)) {
      next_line_is_title = true;
    } else if (next_line_is_title) {
      for (size_t i = 0; i < TITLE_MULTIPLIER; ++i) {
        if (fold) do_folded_line(line, len, &chains);
        else do_line(line, &chains);
      }
      next_line_is_title = false;
    } else if (strncmp(line, "END ARTICLE:", 12) && strncmp(line, "</doc>", 6)) {
      if (fold) do_folded_line(line, len, &chains);
      else do_line(line, &chains);
    }

    if (chains.size() >= CHAINS_PER_FILE) {
      write_index(prefix, filecount++, &chains);
      if (filecount % 100 == 0)
        fprintf(stderr, "make-index %s: %d files written\n",
                prefix, filecount);
    }
  }

  free(folded);
  if (chains.size() > 0) write_index(prefix, filecount++, &chains);
  fprintf(stderr, "make-index %s: done, %d files written\n", prefix, filecount);
  return 0;
}
