PRODUCT PHOTOS — how to add them
================================

Only use photos of the REAL part you actually sell (taken by you, or supplied
by your supplier with permission). Never use a picture of a different part,
a different brand, or a random image from the internet: customers must get
exactly what the photo shows.

1. Photograph the part on a clean, plain (white or light grey) background,
   in good light, with the whole part visible.
2. Save as JPG or WebP, landscape 4:3 (for example 800 x 600 pixels),
   and keep each file under about 150 KB so the page loads fast on mobile.
3. Name the file after the item number:  DEMO-0001.jpg
4. Put the file in this folder (images/products/).
5. In js/data.js find the product and change
        image: null
   to
        image: "images/products/DEMO-0001.jpg"
6. Reload the page. If the file name is wrong, the card automatically falls
   back to the "Photo coming soon" placeholder instead of a broken image.

Later (database phase) photos will be uploaded from the admin dashboard
into Supabase Storage instead.
