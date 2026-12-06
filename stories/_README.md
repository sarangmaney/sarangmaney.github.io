# Photo stories

One file per photo. The Digital Logs page shows them as vertical stories at the top,
and /logs/gallery/ shows them all with their dates and places.

    ---
    title: Up the hill together
    date: 2023-06-21          (YYYY-MM-DD; leave empty if unknown, it then sorts last)
    place: Pune, Maharashtra  (town and state only; no exact address or coordinates)
    photo: /img/stories/hill-trek-group.jpg
    alt: A large group photo on a misty hillside   (describes the photo for screen readers)
    draft: true               (optional: hides the story)
    ---
    Write the story here, in Markdown, under the second --- line.

Files starting with _ (like this one) are ignored. Run `python3 build.py` after editing.
