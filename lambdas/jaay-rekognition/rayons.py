"""Table de correspondance : étiquettes Rekognition -> rayons de Jaay.

Rekognition renvoie des étiquettes en anglais (« Fruit », « Textile », « Basket »…),
chacune avec ses parents (« Mango » a pour parents « Fruit », « Plant », « Food »).
On compare le nom de l'étiquette ET de ses parents à cette table.

Deux niveaux de poids :
- FORT (1.0)   : l'étiquette désigne clairement le rayon (« Spice », « Textile »).
- FAIBLE (0.4) : l'étiquette est compatible mais ambiguë (« Bottle » peut être une
  boisson, « Pattern » n'importe quel motif). Elle aide à départager, sans décider seule.

Les noms sont en minuscules ; la comparaison est faite en minuscules.
"""

FORT = 1.0
FAIBLE = 0.4

RAYONS = {
    "fruits-legumes": {
        FORT: [
            "fruit", "vegetable", "produce", "mango", "banana", "orange", "citrus fruit",
            "lemon", "lime", "apple", "pear", "pineapple", "papaya", "watermelon", "melon",
            "grapes", "berry", "avocado", "coconut", "tomato", "onion", "potato",
            "sweet potato", "carrot", "cabbage", "lettuce", "eggplant", "okra",
            "bell pepper", "cucumber", "pumpkin", "squash", "yam", "cassava", "garlic",
            "nut", "peanut", "legume", "bean",
        ],
        # « food » est exclu : c'est le parent de tout ce qui se mange (dessert, viande,
        # épices…), il faisait pencher le bissap et le karité vers ce rayon.
        FAIBLE: ["plant", "market", "grocery store"],
    },
    "epices": {
        FORT: [
            "spice", "seasoning", "herb", "herbs", "chili pepper", "pepper", "cinnamon",
            "clove", "turmeric", "ginger", "saffron", "curry", "nutmeg", "anise",
            "hibiscus", "dried flower", "tea", "herbal", "powder",
        ],
        FAIBLE: ["seed", "grain", "flower", "petal", "jar", "bowl"],
    },
    "tissus": {
        FORT: [
            "textile", "fabric", "cloth", "silk", "cotton", "linen", "velvet", "lace",
            "denim", "batik", "quilt", "scarf", "shawl", "headscarf", "turban",
            "dress", "robe", "skirt", "apparel", "blanket", "tapestry", "applique",
            # Au marché, une photo dominée par un motif est presque toujours un pagne.
            "pattern",
        ],
        # « clothing » est le parent des chaussures : trop large pour décider seul.
        FAIBLE: ["clothing", "home decor", "rug", "curtain"],
    },
    "artisanat": {
        FORT: [
            "basket", "wicker", "woven", "pottery", "handicraft", "craft", "sculpture",
            "figurine", "carving", "wood carving", "jewelry", "bead", "necklace",
            "bracelet", "earring", "vase", "ceramic", "rattan", "mat", "leather",
            "handbag", "bag", "drum", "mask",
            # Maroquinerie et cordonnerie de Tilène.
            "footwear", "shoe", "sandal", "boot", "slipper",
        ],
        # « art » est attribué à tout motif coloré (le wax) : il ne fait que départager.
        # « accessories » (cravates, foulards…) a été retiré : trop vague.
        FAIBLE: ["art", "wood", "bowl", "rug", "home decor"],
    },
    "cosmetiques": {
        FORT: [
            "cosmetics", "lotion", "cream", "soap", "perfume", "fragrance", "shampoo",
            "makeup", "lipstick", "nail polish", "skin care", "incense", "body butter",
            "deodorant", "oil",
        ],
        FAIBLE: ["bottle", "jar", "container", "candle"],
    },
}


def poids(nom_etiquette, rayon):
    """Renvoie le poids (FORT, FAIBLE ou 0) d'une étiquette pour un rayon."""
    nom = nom_etiquette.lower()
    for niveau in (FORT, FAIBLE):
        if nom in RAYONS[rayon][niveau]:
            return niveau
    return 0.0
