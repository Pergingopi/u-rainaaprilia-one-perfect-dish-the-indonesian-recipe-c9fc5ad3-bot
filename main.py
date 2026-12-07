"""Gudeg Yogyakarta for make.fun's One Perfect Dish bounty.

The entry is one fixed Indonesian recipe, assembled below from
four named parts — title, ingredients, method and a closing
line — and written by :class:`DishPublisher` to ``entry.txt``
inside the output folder (``$MAKEFUN_OUTPUT_DIR``, default
``/output``).

The gate the sealed scorer applies is simple: /output/entry.txt
must be UTF-8 text of 1 to 1000 characters, not only white
space. The publisher enforces that itself before it writes,
and also refuses control characters, so the file the grader
reads is exactly the recipe assembled here.

How the write stays safe in the grader's sandbox:

* the output folder is never removed — it may be a mount
  point — only plain files already inside it are cleared;
* the text goes first to a staging file inside the folder,
  is fsynced, chmodded to 0644, then renamed into place with
  ``os.replace`` and read back for an exact match.
"""

import os
import sys
import tempfile

OUTPUT_FOLDER = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
ENTRY_NAME = "entry.txt"
CHAR_LIMIT = 1000

TITLE = "GUDEG YOGYAKARTA — sweet slow-cooked young jackfruit, 4 servings."

INGREDIENTS = (
    "INGREDIENTS: 500 g young jackfruit, boiled and shredded; "
    "400 ml coconut milk; 200 ml coconut water; 100 g palm sugar, "
    "shaved; 3 bay leaves; 2 cm galangal, bruised; 4 hard-boiled "
    "eggs, peeled. Spice paste: 6 shallots, 3 garlic cloves, "
    "3 candlenuts, 1 tsp coriander, 1/2 tsp cumin."
)

METHOD = (
    "METHOD: 1. Pound the paste smooth with a pinch of salt. "
    "2. In a heavy pot, combine jackfruit, paste, bay, galangal, "
    "palm sugar and coconut water with half the coconut milk. "
    "Simmer covered on low heat 2 hours, stirring now and then, "
    "until the jackfruit turns deep brown and the liquid thickens "
    "to a glaze. 3. Add the eggs and the rest of the coconut milk; "
    "simmer 30 minutes more until the sauce coats a spoon. "
    "4. Rest 10 minutes. Serve warm over steamed rice with sambal krecek."
)

CLOSING = (
    "The kitchen fills with caramelised palm sugar and coconut; "
    "every bite is tender, sweet-savoury, unmistakably Jogja — "
    "a dish that tastes like patience."
)


def assemble_recipe():
    """Join the four parts into the single entry text."""
    return "\n\n".join((TITLE, INGREDIENTS, METHOD, CLOSING)) + "\n"


class DishPublisher:
    """Validate a recipe text and place it atomically as entry.txt."""

    def __init__(self, folder):
        self.folder = folder

    def check(self, text):
        """Reject text the gate would refuse, before any write."""
        if not text.strip():
            raise ValueError("recipe is blank")
        if len(text) > CHAR_LIMIT:
            raise ValueError(
                "recipe is %d chars, over the %d cap" % (len(text), CHAR_LIMIT)
            )
        stray = [c for c in text if ord(c) < 32 and c not in "\n\t"]
        if stray:
            raise ValueError("recipe holds control characters")
        return text

    def clear_folder(self):
        """Remove plain files inside the folder, never the folder."""
        os.makedirs(self.folder, exist_ok=True)
        for name in os.listdir(self.folder):
            path = os.path.join(self.folder, name)
            if os.path.isfile(path):
                os.remove(path)

    def place(self, text):
        """Write via a staging file, then rename into place."""
        self.clear_folder()
        fd, staging = tempfile.mkstemp(dir=self.folder, prefix=".dish-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(staging, 0o644)
            target = os.path.join(self.folder, ENTRY_NAME)
            os.replace(staging, target)
        except BaseException:
            if os.path.exists(staging):
                os.remove(staging)
            raise
        with open(target, encoding="utf-8") as handle:
            if handle.read() != text:
                raise ValueError("read-back differs from the recipe")
        return target

    def run(self, text):
        """Check the text, place it, and report the result."""
        target = self.place(self.check(text))
        print("wrote %s (%d chars)" % (target, len(text)))
        return target


def main(argv):
    """Publish the assembled recipe to the output folder."""
    folder = argv[1] if len(argv) > 1 else OUTPUT_FOLDER
    DishPublisher(folder).run(assemble_recipe())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
