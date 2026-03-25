<!-- Simple SVG icons for extension (to be replaced with actual PNG icons) -->
<!-- To create proper icons, use an image editor or online tool to create 16x16, 48x48, and 128x128 PNG files -->
<!-- For now, create basic placeholder icons by converting these SVGs -->

<!-- icon16.png: 16x16 cart icon -->
<svg width="16" height="16" viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg">
  <path fill="#667eea" d="M0 1.5A.5.5 0 0 1 .5 1H2a.5.5 0 0 1 .485.379L2.89 3H14.5a.5.5 0 0 1 .491.592l-1.5 8A.5.5 0 0 1 13 12H4a.5.5 0 0 1-.491-.408L2.01 3.607 1.61 2H.5a.5.5 0 0 1-.5-.5zM5 12a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm7 0a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm-7 1a1 1 0 1 1 0 2 1 1 0 0 1 0-2zm7 0a1 1 0 1 1 0 2 1 1 0 0 1 0-2z"/>
</svg>

<!-- icon48.png: 48x48 cart icon -->
<svg width="48" height="48" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
  <rect width="48" height="48" fill="#667eea" rx="8"/>
  <path fill="white" d="M12 16l3 16h18l3-16H12zm6 20a3 3 0 100 6 3 3 0 000-6zm12 0a3 3 0 100 6 3 3 0 000-6z"/>
</svg>

<!-- icon128.png: 128x128 cart icon -->
<svg width="128" height="128" viewBox="0 0 128 128" xmlns="http://www.w3.org/2000/svg">
  <rect width="128" height="128" fill="#667eea" rx="24"/>
  <path fill="white" d="M32 42l8 42h48l8-42H32zm16 54a8 8 0 100 16 8 8 0 000-16zm32 0a8 8 0 100 16 8 8 0 000-16z"/>
</svg>

Instructions: 
1. Open each SVG in a browser
2. Take a screenshot or use an SVG-to-PNG converter
3. Save as icon16.png, icon48.png, icon128.png
4. Place in browser_extension folder

Alternatively, use this PowerShell command to create placeholder images (requires ImageMagick):
magick convert -size 16x16 xc:#667eea icon16.png
magick convert -size 48x48 xc:#667eea icon48.png
magick convert -size 128x128 xc:#667eea icon128.png
