"""Print app.ini as JSON, without secrets."""
import configparser
import json
import sys

SECRET = {"security", "oauth2", "mailer", "database"}
SECRET_WORDS = ("SECRET", "TOKEN", "PASS")

parser = configparser.ConfigParser(interpolation=None, strict=False)
parser.optionxform = str
with open(sys.argv[1], encoding="utf-8") as handle:
    parser.read_string("[global]\n" + handle.read())
print(json.dumps({
    section: {k: v for k, v in parser[section].items() if not any(w in k for w in SECRET_WORDS)}
    for section in parser.sections() if section not in SECRET
}))
