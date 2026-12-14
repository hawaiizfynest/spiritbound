"""Original 32×40 overworld figures, drawn on a shared foot line."""
import pygame

# Coat highlight/mid/shadow, hair, skin, accessory, and outfit.
DESIGNS = {
    "player":          ("85f3d4 27a9a0 255076 34304c e19868 ff8b45", "scarf"),
    "mentor_wren":     ("bca7df 8265ad 4c3d77 c8c1c4 dba781 f5cb79", "mantle"),
    "elder_mara":      ("c59bc4 956a91 563b67 ddd2cd cd957e f1c68e", "cane"),
    "villager":        ("b7d082 72995f 43674e 5e4336 c58d66 f1d9a3", "headwrap"),
    "kid":             ("ee9a74 c96067 824055 4d3439 ebb281 f8d27e", "cap"),
    "fisher_pell":     ("a5cad9 5184a3 385570 63493a bf855e edbf74", "fisher"),
    "scholar_aldo":    ("cbb8d6 8d6d9c 574266 584453 b47b68 eccf9e", "glasses"),
    "tomas":           ("efc17a b08250 714741 503335 d59162 f3dbaf", "apron"),
    "tender_iris":     ("f3eae4 cbb4cb 7c6a93 966074 efb48e d96077", "medic"),
    "patient":         ("aee0dc 649c99 426977 80563d e1a77f f4e4ca", "wrap"),
    "gran_edda":       ("e9a99b b77780 774757 d7c5ae c38869 f6d7a2", "bun"),
    "little_pim":      ("f8da8a d59758 a0574a 73483b d19469 e98972", "tuft"),
    "bookkeeper_toll": ("b3c7dc 707da5 444b74 594950 dda17a f5d089", "ledger"),
    "rival_kade":      ("f99a77 d05262 82344c 3f3048 c99670 f8c768", "headband"),
    "hiker_bem":       ("e0b977 a28255 5f5949 574031 bf875e a8ba76", "pack"),
    "masked_bandit":   ("9f8bad 675779 493853 383042 be8370 e48386", "hood"),
    "ranger_sela":     ("b4d398 609a7b 345e53 503344 b47d65 f0c378", "ranger"),
    "keeper_fen":      ("a1c3b6 59827b 344c5f ccbbb2 bb7e60 f4c365", "fisher"),
    "tavi":            ("f5c674 c98a50 754a58 46374d b5795d 9bd3be", "cap"),
    "mira":            ("dcd0a1 729e9b 3d677c 4a343f ce946f e6b569", "apron"),
    "dockhand_olin":   ("c0b5ac 7b7f91 4f4b6c 5b3a34 daa277 e3b66a", "wrap"),
    "scout_neri":      ("d2bf88 948256 56554b 533849 9b644d b5d5c1", "ranger"),
    "guide_luma":      ("c1d9e3 668dad 404e73 684864 d09b73 d9e8b3", "scarf"),
    "host_valea":      ("dfc2e0 a27394 63516e c8c1c6 b7795e ddc693", "apron"),
    "warden_isel":    ("c3d6d9 608f9e 3d536c 574550 af735c f4d093", "mantle"),
    "keeper_aria":    ("c7e7a0 6da975 345c4e 4e3d3c d39a74 f4d884", "ranger"),
    "herbalist_fen":  ("b5ddd0 579f8b 315666 6e4c45 c88973 f0d58b", "fisher"),
    "canopy_child":   ("d9e889 87b15a 3e5b4d 69463d e6a879 f6d47e", "cap"),
    "miller_toma":    ("e4b36f a56c4e 5a3b40 69453f d19068 f1d17d", "apron"),
    "trader_moss":     ("c6e580 54895b 355560 624247 b57554 f7bb50", "pack"),
    "trader_suri":     ("ffbd90 cb5e62 6a425b 45304d c17f58 91ece2", "headwrap"),
    "miller_apprentice": ("c3d6c1 6e9b8d 3b5360 584641 d39a77 f0d38c", "headband"),
}

INK = "262133"


def _mix(base, toward, fraction):
    channels = zip(bytes.fromhex(base), bytes.fromhex(toward))
    return ''.join(f'{round(a + (b - a) * fraction):02x}' for a, b in channels)


def character(design, facing, pose=0):
    colors, outfit = design
    light, cloth, shade, hair, skin, trim = colors.split()
    skin_hi = _mix(skin, "ffe5af", .48)
    skin_lo = _mix(skin, "974f61", .42)
    hair_hi = _mix(hair, "f3bd8f", .32)
    hair_lo = _mix(hair, INK, .46)
    trousers = _mix(shade, "334b65", .58)
    boot = _mix(trousers, "8e655f", .32)

    side = facing == "right"
    back = facing == "up"
    child = outfit in {"cap", "tuft"}
    elder = outfit in {"cane", "bun"}
    broad = outfit in {"pack", "apron", "fisher"}
    coat = outfit in {"mantle", "cane", "bun", "hood"}
    head_y = 4 + (6 if child else 2 if elder else 0) + int(bool(pose))
    shoulder = head_y + 12
    waist = 30 if coat else 29 if child else 28
    center = 16
    half = 4 if side or child else 7 if broad else 6
    left, right = center - half, center + half - 1
    img = pygame.Surface((32, 40), pygame.SRCALPHA)

    def p(color, *points):
        pygame.draw.polygon(img, "#" + color, points)

    def shape(color, *points):
        p(color, *points)
        pygame.draw.polygon(img, "#" + INK, points, 1)

    def r(color, x, y, w=1, h=1):
        img.fill("#" + color, (x, y, w, h))

    def boot_at(x, foot_y, hip, far):
        toe = 2 if side else 0
        shape(boot if far else trousers, (hip-3, waist-2), (hip+2, waist-2),
              (x+2, foot_y-6), (x+1, foot_y-4), (x+2+toe, foot_y-2), (x+2+toe, foot_y),
              (x-3, foot_y), (x-4, foot_y-2), (x-3, foot_y-4), (x-3, foot_y-6))
        if not far:
            p(_mix(trousers, light, .22), (hip-2, waist+1), (hip, waist+1),
              (x-1, foot_y-5), (x-2, foot_y-5))
        r(boot, x-1, foot_y-2, 4+toe, 1)
        if not far:
            r(_mix(boot, light, .42), x-1, foot_y-2, 2+toe)

    # Anchor the planted foot in every walk frame. In profile the near leg
    # travels in the opposite direction to the near sleeve.
    if side:
        swing = (0, 4, -4)[pose]
        boot_at(15-swing, 36 if pose == 1 else 38, 15, True)
        boot_at(16+swing, 36 if pose == 2 else 38, 16, False)
    else:
        boot_at(12, 35 if pose == 1 else 38, 13, pose == 1)
        boot_at(19, 35 if pose == 2 else 38, 18, pose == 2)

    has_pack = outfit in {"scarf", "pack", "ranger", "fisher"}
    if has_pack and side:
        shape("896053", (9, shoulder+1), (13, shoulder), (15, shoulder+4),
              (14, waist+2), (9, waist+2), (7, waist-1), (7, shoulder+4))
        p("b8875d", (9, shoulder+3), (11, shoulder+2), (12, shoulder+4), (11, waist), (8, waist-1))
        r(trim, 9, waist-3, 2)

    def sleeve(x, shift, lift=0, far=False):
        reach = x + shift
        y = min(32, waist + 1 - lift)
        shape(skin_lo if far else skin, (reach-1, y-3), (reach+2, y-3),
              (reach+2, y-1), (reach+1, y), (reach-1, y), (reach-2, y-1))
        shape(shade if far else cloth, (x-1, shoulder+1), (x+2, shoulder+1),
              (reach+2, y-3), (reach+1, y-2), (reach-2, y-2), (reach-2, y-4))
        if not far:
            r(light, reach-1, y-4, 2)
            r(skin_hi, reach, y-1)

    # Split capes and loose scarf ends sit behind the shoulders, not the face.
    if outfit in {'mantle', 'hood', 'scarf', 'headband'}:
        trail = 3 if pose else 1
        if coat:
            shape(shade, (12,shoulder), (20,shoulder), (26,31), (17,29), (8,32), (5,31))
            p(cloth, (12,shoulder+3), (10,29), (7,30))
            r(trim, 7, 30, 3)
        else:
            y = shoulder+2
            shape(_mix(trim, 'c93547', .64), (15,y), (9,y-1), (3,y+trail),
                  (1,y+6), (5,y+5), (4,y+8), (10,y+4), (16,y+4))
            p(trim, (5,y+trail), (11,y), (14,y+1), (8,y+2), (3,y+5))
    swing = (0, -3, 3)[pose] if side else 0
    sleeve(right if not side else 19, (1 if not side else -swing), 2 if pose == 1 else 0, True)
    hem = 2 if coat and not side else 0
    shape(cloth, (left+2, shoulder-1), (right-2, shoulder-1), (right, shoulder+2),
          (right-1, waist-3), (right+hem, waist), (left-hem, waist), (left+1, waist-3),
          (left, shoulder+2))
    p(shade, (right-2, shoulder+2), (right-1, shoulder+3), (right-2, waist-3),
      (right+hem-1, waist-1), (left-hem+1, waist-1), (left+3, waist-3), (right-4, waist-3))
    p(light, (left+1, shoulder+2), (left+3, shoulder), (right-3, shoulder),
      (right-4, shoulder+2), (left+2, shoulder+4), (left+2, min(waist-3, shoulder+6)))

    if has_pack and back:
        shape("9a6853", (12, shoulder+1), (19, shoulder+1), (21, shoulder+4),
              (20, waist), (11, waist), (10, shoulder+4))
        p("c99262", (12, shoulder+2), (19, shoulder+2), (19, shoulder+4), (12, shoulder+5))
        r(trim, 14, waist-3, 3, 2)
    elif outfit in {"apron", "medic"}:
        if not back:
            p(trim if outfit == "apron" else "e8dbe1", (15, shoulder+2), (right-1, shoulder+2),
              (right-1, waist-1), (13, waist-1))
            r(shade, right-4, waist-4, 3)
        else:
            r(trim, left+2, waist-4, right-left-3)
    elif outfit in {"scarf", "headband", "mantle", "hood", "ranger"}:
        p(trim, (left+1, shoulder), (right-1, shoulder), (right-2, shoulder+2),
          (17, shoulder+3), (17, min(waist-2, shoulder+7)), (14, min(waist-2, shoulder+6)),
          (14, shoulder+3), (left+2, shoulder+2))
        r(_mix(trim, "fff2c8", .5), 14, shoulder+1, 3)
    else:
        r(trim, 16, min(waist-3, shoulder+5), 2, 2)

    if has_pack and back:
        r('553542', 11, waist-6, 10, 1)
        r('e8a057', 12, waist-5, 7, 1)
        for x in (12, 18):
            r('764542', x, waist-8, 2, 8)
            r('ffdc84', x, waist-5, 2, 2)
        r('ffedb1', 15, waist-4, 1, 2)
    elif not child:
        r('463247', left+1, waist-3, right-left-1, 2)
        r('a96145', left+1, waist-3, half, 1)
        r('ffe69e', 18 if side else 15, waist-3, 2, 2)
        if not side and not back:
            for i in range(4):
                r(light, left+2+i, shoulder+2+i, 2)
            r(trim, 18, waist-6, 1, 2)
        if coat:
            r(trim, left-hem+1, waist-1, right-left+2*hem-1)
    near_x = 14 if side else left
    sleeve(near_x, swing if side else -1, 2 if pose == 2 else 0)
    if outfit in {"cane", "fisher"}:
        bx = 23 if side else 25
        shape("b38a65", (bx-2, waist-2), (bx, waist-4), (bx+2, waist-3),
              (bx+2, waist-2), (bx+1, waist-1), (bx+1, 38), (bx-1, 38), (bx-1, waist-2))
        r(trim, bx, waist-2, 1, 37-waist)
    if outfit == "ledger" and not back:
        shape("96644e", (19, waist-5), (24, waist-5), (24, waist+1), (19, waist+1))
        r(trim, 20, waist, 4)

    # Angled skull and jaw, with a shorter depth in strict profile.
    def head(color, *points, outline=False):
        draw = shape if outline else p
        draw(color, *((x, head_y + y) for x, y in points))

    if outfit == "bun":
        head(hair, (11,0),(12,-3),(15,-4),(18,-3),(19,0),(17,3),(12,3), outline=True)
        r(hair_hi, 13, head_y-2, 3)
    if side:
        head(skin, (10,4),(12,1),(17,0),(20,1),(22,4),(22,6),(24,8),
             (22,9),(22,11),(19,13),(14,13),(11,11),(9,8), outline=True)
        head(skin_hi, (18,5),(20,4),(21,6),(21,8),(22,8),(21,10),(18,10),(16,9))
        head(hair, (10,4),(12,1),(17,0),(20,1),(22,4),(20,5),(17,4),(16,7),
             (13,7),(13,10),(11,11),(9,8), outline=True)
        head(hair_hi, (11,4),(13,2),(17,1),(19,2),(15,3),(13,5))
        r(skin_lo, 14, head_y+8, 2, 2)
        r(INK, 20, head_y+6, 1, 2)
        r(skin_lo, 20, head_y+11, 2)
    else:
        head(hair if back else skin, (8,5),(10,2),(13,0),(18,0),(22,2),(24,5),(24,9),
             (22,11),(19,13),(13,13),(10,11),(8,9), outline=True)
        if back:
            head(hair_lo, (9,6),(12,7),(16,9),(22,7),(23,9),(20,12),(13,12),(10,10))
            head(hair_hi, (10,5),(12,2),(16,1),(19,2),(16,4),(12,6))
            r(skin_lo, 14, head_y+12, 4)
        else:
            head(skin_hi, (10,7),(13,5),(19,5),(21,7),(21,10),(18,11),(13,11),(11,9))
            head(hair, (8,5),(10,2),(13,0),(18,0),(22,2),(24,5),(24,8),(22,8),
                 (21,5),(17,6),(14,4),(12,7),(10,7),(9,9), outline=True)
            head(hair_hi, (10,4),(13,1),(17,1),(19,2),(15,2),(12,5))
            r(INK, 12, head_y+7, 2, 2)
            r(INK, 19, head_y+7, 2, 2)
            r(skin_lo, 15, head_y+11, 3)

    if not back:
        for x in ([20] if side else [12, 19]):
            r(INK, x, head_y+7, 2, 3)
            r('fff6dc', x, head_y+7)
            r(shade, x+1, head_y+9)
            r(skin_lo, x-1, head_y+10, 2)
    # Differentiate people with the same profession in silhouette, even from behind.
    if design in (DESIGNS['player'], DESIGNS['rival_kade']):
        head(hair, (8,9),(6,5),(9,5),(7,1),(13,2),(15,-3),(17,0),(23,-1),
             (22,2),(26,4),(22,5),(20,4),(16,7),(16,4),(11,6),(11,10), outline=True)
        head(hair_hi, (9,3),(13,3),(15,0),(16,2),(21,1),(17,3),(13,4))
        r('f3a05c', 10, head_y+5, 2)
        if back:
            head(hair_lo, (9,6),(13,7),(16,6),(22,5),(22,10),(18,13),(11,11))
            r(trim, 10, head_y+13, 11, 2)
    elif design in (DESIGNS['guide_luma'], DESIGNS['mira'], DESIGNS['ranger_sela'],
                    DESIGNS['tender_iris'], DESIGNS['host_valea']):
        head(hair, (12,1),(8,4),(7,11),(5,15),(8,14),(9,18),(12,14),(10,8), outline=True)
        head(hair_hi, (9,6),(9,11),(7,13))
        r(trim, 7, head_y+12, 4, 2)
        if not side:
            head(hair_lo, (22,3),(25,6),(24,11),(26,16),(23,15),(21,12),(22,9), outline=True)
    elif outfit in {'mantle', 'ledger', 'glasses', 'apron'}:
        head(hair, (8,8),(7,3),(11,1),(16,-2),(21,0),(24,3),(20,3),(16,2),(10,5), outline=True)
        head(hair_hi, (9,4),(12,1),(16,0),(19,1),(15,1))

    if outfit in {"cap", "ranger", "pack", "fisher", "headwrap", "wrap", "medic"}:
        brim = 26 if side else 25 if outfit in {"pack", "fisher"} else 24
        hat, cap_light = (cloth, light) if outfit not in {"wrap", "medic"} else (trim if outfit == "wrap" else light, "fff0d8")
        head(hat, (8,5),(10,3),(11,0),(15,-1),(20,-1),(22,1),(23,4),(brim,5),
             (brim,6),(20,7),(12,6),(8,7), outline=True)
        head(cap_light, (11,3),(13,1),(18,0),(21,2),(19,3),(13,3))
        r(trim if outfit != "wrap" else light, 12, head_y+4, 9)
        if outfit in {'ranger', 'fisher', 'pack'}:
            head(shade, (5,5),(13,4),(23,4),(28,6),(18,6),(5,7), outline=True)
            r(light, 8, head_y+5, 13)
            if outfit == 'ranger':
                head(trim, (9,5),(4,2),(3,-2),(8,0),(10,3), outline=True)
                r('ffefae', 6, head_y+1, 2)
            elif design == DESIGNS['trader_moss']:
                head('74c177', (11,3),(7,2),(5,-2),(10,-1),(12,2), outline=True)
                r(trim, 10, head_y+2, 3, 3)
            elif design == DESIGNS['keeper_fen']:
                r(trim, 15, head_y+1, 3, 4)
                if not back:
                    head(hair, (11,10),(16,12),(22,10),(20,14),(16,16),(12,14))
        if outfit == "medic" and not back:
            rx = 19 if side else 16
            r("d96077", rx, head_y+1, 1, 4)
            r("d96077", rx-1, head_y+2, 3)
    elif outfit in {"cane", "glasses", "ledger"} and not back:
        r(INK, 18 if side else 10, head_y+7, 5 if side else 12)
        r(trim, 19 if side else 11, head_y+8, 2)
        if not side:
            r(trim, 19, head_y+8, 2)
    elif outfit == "headband":
        head(trim, (9,5),(13,4),(21,3),(23,4),(23,5),(18,5),(10,7))
        if side or back:
            head(cloth, (9,4),(6,6),(8,6),(6,9),(11,6), outline=True)
    elif outfit == "hood":
        head(cloth, (8,8),(8,4),(10,1),(14,-1),(18,-1),(22,1),(24,4),(24,7),
             (22,6),(20,4),(14,4),(11,6),(11,10),(9,10), outline=True)
        head(light, (10,4),(12,1),(16,0),(19,1),(15,1),(12,4))
        if not back:
            head(shade, (11,9),(16,10),(22,8),(23,10),(20,13),(14,13),(11,11), outline=True)
    elif outfit == "tuft":
        head(hair, (12,3),(11,0),(13,-2),(15,0),(18,-2),(18,1),(21,2),(16,4), outline=True)
    elif outfit == "mantle" and not back:
        head(hair, (10,9),(13,10),(15,9),(17,10),(20,9),(22,10),(19,13),(14,13),(11,11))
        r(hair_hi, 15, head_y+11, 3)
    if design == DESIGNS['trader_suri']:
        head(cloth, (10,6),(6,4),(4,6),(8,9),(5,16),(9,14),(11,8), outline=True)
        head(trim, (7,5),(10,3),(12,6),(9,9), outline=True)
        r('fff6dc', 9, head_y+5, 2)
        r(trim, 10, head_y+12, 2, 3)
    if child and back:
        # A little cross-body pouch and contrasting clasp below the collar.
        for i in range(6):
            r('6b4146', 18-i, shoulder+1+i, 2)
            r(trim, 18-i, shoulder+i)
        shape('a45842', (10,27), (15,26), (17,30), (11,31))
        r('ffd789', 12, 28, 3)
        if outfit == 'cap':
            r(shade, 13, head_y+4, 6, 3)
            r(trim, 14, head_y+5, 4)
    if outfit == 'scarf':
        x = 16 if side else 11
        r('a74046', x, head_y+15, 8, 2)
        r(trim, x, head_y+14, 8, 2)
        r('ffdf86', x+1, head_y+14, 4)
        r('fff1bc', x+1, head_y+15)
    elif design == DESIGNS['warden_isel']:
        head('dbe9dc', (10,14),(15,16),(21,14),(20,18),(16,19),(11,17))
        r('eb9649', 15, head_y+17, 3, 2)
    elif outfit == 'hood':
        r(trim, 15, head_y+1, 2, 3)
        r('ffe6aa', 14, head_y+2, 4)
    return img
