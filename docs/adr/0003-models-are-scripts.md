# Models are scripts that Blender builds

Every model in the game is a Python function that puts simple shapes together, and Blender turns it into a file for Godot. Nobody sculpts by hand, and the scripts are what we keep, not `.blend` files.

There are more than 300 models, and every part has to join every other. In a script, a shoulder is at the same place on all twelve bodies because they share a number. A change to how edges are bevelled or shaded reaches every model by building them again. It also means that the difference between two versions can be read.

SolidCraft, a CAD program, was the other choice. It's made for exact solids that will be printed or machined. A game needs the opposite: few triangles, worn edges, shade worked out in advance, and wheels and legs as separate pieces. So it wasn't used.

The price is that soft, organic shapes are harder to make this way than by hand. Trees and the few animals took the most work.
