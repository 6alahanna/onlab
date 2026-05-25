import sys

INF = float('inf')

# ==========================================
# 1. SZUBRUTIN: Éltiltások iteratív keresése
# ==========================================
def get_forbidden_edges(n, m, rank_fiu, rank_lany, F):
    valid = {i: {j: True for j in range(1, m+1)} for i in range(1, n+1)}
    
    # Eseménynapló az asztali alkalmazás animációjához
    esemeny_log = []
    
    # 1. Kezdeti összeférhetetlenségek (INF) beállítása
    for i in range(1, n+1):
        for j in range(1, m+1):
            if rank_fiu[i][j] == INF or rank_lany[j][i] == INF:
                valid[i][j] = False
                esemeny_log.append({
                    "action": "disable",
                    "edge": (i, j),
                    "reason": "Kezdeti összeférhetetlenség (INF)",
                    "lemma": "Előfeldolgozás",
                    "rule_point": "0.1",
                    "details": f"Az F{i}-L{j} él legalább egyik oldalon nem szerepel a preferencialistában (INF)."
                })
                
    # 2. Kezdeti F tiltások alkalmazása
    for f, l in F:
        if valid[f][l]: # Csak akkor logoljuk, ha eddig nem volt tiltva
            valid[f][l] = False
            esemeny_log.append({
                "action": "disable",
                "edge": (f, l),
                "reason": "Kézi tiltás az F halmazból",
                "lemma": "Előfeldolgozás",
                "rule_point": "0.2",
                "details": f"Az F{f}-L{l} él explicit tiltott élként lett megadva az F halmazban."
            })

    changed = True
    lepes_szamlalo = 0
    
    while changed:
        changed = False
        lepes_szamlalo += 1
        
        # Iteráció kezdetének logolása (opcionális, de jó a GUI-n a tagoláshoz)
        esemeny_log.append({
            "action": "iteration_start", 
            "step": lepes_szamlalo
        })
        
        # --- 1. NORMÁL ÉLTILTÁSI LEMMA ---
        for f in range(1, n+1):
            best_rank = INF
            for l in range(1, m+1):
                if valid[f][l] and rank_fiu[f][l] < best_rank:
                    best_rank = rank_fiu[f][l]
                    
            if best_rank != INF:
                for l in range(1, m+1):
                    if valid[f][l] and rank_fiu[f][l] == best_rank:
                        for masik_f in range(1, n+1):
                            if masik_f != f and valid[masik_f][l]:
                                if rank_lany[l][f] < rank_lany[l][masik_f]:
                                    valid[masik_f][l] = False
                                    changed = True
                                    esemeny_log.append({
                                        "action": "disable",
                                        "edge": (masik_f, l),
                                        "reason": f"Normál Lemma: A(z) {l}. lány jobban preferálja a(z) {f}. fiút, mint a(z) {masik_f}. fiút.",
                                        "lemma": "Normál éltiltási lemma",
                                        "rule_point": "1.1",
                                        "details": (
                                            f"Fix lány: L{l}. Referencia fiú: F{f} (aktuális legjobb fiú-opció a releváns vizsgálatban). "
                                            f"Mivel L{l} rangsora szerint F{f} jobb, mint F{masik_f}, ezért az F{masik_f}-L{l} él tiltódik."
                                        )
                                    })

        for l in range(1, m+1):
            best_rank = INF
            for f in range(1, n+1):
                if valid[f][l] and rank_lany[l][f] < best_rank:
                    best_rank = rank_lany[l][f]
                    
            if best_rank != INF:
                for f in range(1, n+1):
                    if valid[f][l] and rank_lany[l][f] == best_rank:
                        for masik_l in range(1, m+1):
                            if masik_l != l and valid[f][masik_l]:
                                if rank_fiu[f][l] < rank_fiu[f][masik_l]:
                                    valid[f][masik_l] = False
                                    changed = True
                                    esemeny_log.append({
                                        "action": "disable",
                                        "edge": (f, masik_l),
                                        "reason": f"Normál Lemma: A(z) {f}. fiú jobban preferálja a(z) {l}. lányt, mint a(z) {masik_l}. lányt.",
                                        "lemma": "Normál éltiltási lemma",
                                        "rule_point": "1.2",
                                        "details": (
                                            f"Fix fiú: F{f}. Referencia lány: L{l} (aktuális legjobb lány-opció a releváns vizsgálatban). "
                                            f"Mivel F{f} rangsora szerint L{l} jobb, mint L{masik_l}, ezért az F{f}-L{masik_l} él tiltódik."
                                        )
                                    })

        # --- 2. FORDÍTOTT ÉLTILTÁSI LEMMA (INVERZ) ---
        for f in range(1, n+1):
            worst_rank = -1
            for l in range(1, m+1):
                if valid[f][l] and rank_fiu[f][l] != INF and rank_fiu[f][l] > worst_rank:
                    worst_rank = rank_fiu[f][l]
                    
            if worst_rank != -1:
                for l in range(1, m+1):
                    if valid[f][l] and rank_fiu[f][l] == worst_rank:
                        for masik_f in range(1, n+1):
                            if masik_f != f and valid[masik_f][l]:
                                if rank_lany[l][masik_f] < rank_lany[l][f]:
                                    valid[masik_f][l] = False
                                    changed = True
                                    esemeny_log.append({
                                        "action": "disable",
                                        "edge": (masik_f, l),
                                        "reason": f"Inverz Lemma: A(z) {l}. lány jobban preferálja a(z) {masik_f}. fiút, mint a(z) {f}. fiút (aki a legrosszabb opció).",
                                        "lemma": "Fordított (inverz) éltiltási lemma",
                                        "rule_point": "2.1",
                                        "details": (
                                            f"Fix lány: L{l}. Referencia fiú: F{f} (aktuális legrosszabb még engedélyezett opció). "
                                            f"Mivel L{l} inkább F{masik_f}-et választaná F{f} helyett, az F{masik_f}-L{l} él tiltódik."
                                        )
                                    })

        for l in range(1, m+1):
            worst_rank = -1
            for f in range(1, n+1):
                if valid[f][l] and rank_lany[l][f] != INF and rank_lany[l][f] > worst_rank:
                    worst_rank = rank_lany[l][f]
                    
            if worst_rank != -1:
                for f in range(1, n+1):
                    if valid[f][l] and rank_lany[l][f] == worst_rank:
                        for masik_l in range(1, m+1):
                            if masik_l != l and valid[f][masik_l]:
                                if rank_fiu[f][masik_l] < rank_fiu[f][l]:
                                    valid[f][masik_l] = False
                                    changed = True
                                    esemeny_log.append({
                                        "action": "disable",
                                        "edge": (f, masik_l),
                                        "reason": f"Inverz Lemma: A(z) {f}. fiú jobban preferálja a(z) {masik_l}. lányt, mint a(z) {l}. lányt (aki a legrosszabb opció).",
                                        "lemma": "Fordított (inverz) éltiltási lemma",
                                        "rule_point": "2.2",
                                        "details": (
                                            f"Fix fiú: F{f}. Referencia lány: L{l} (aktuális legrosszabb még engedélyezett opció). "
                                            f"Mivel F{f} inkább L{masik_l}-t választaná L{l} helyett, az F{f}-L{masik_l} él tiltódik."
                                        )
                                    })

    # H halmaz kigyűjtése
    H = set()
    for i in range(1, n+1):
        for j in range(1, m+1):
            if not valid[i][j] and rank_fiu[i][j] != INF and rank_lany[j][i] != INF:
                H.add((i, j))
                
    # Most már a H és a valid mellett a logot is visszaadja
    return H, valid, esemeny_log
# ==========================================
# 2. SZUBRUTIN: Sejtés ellenőrzése
# ==========================================
def verify_bistable_conjecture(n, m, rank_fiu, rank_lany, valid):
    parok = []
    lany_foglalt = set()
    
    for f in range(1, n+1):
        best_rank = INF
        valasztott_l = None
        for l in range(1, m+1):
            if valid[f][l] and rank_fiu[f][l] < best_rank:
                best_rank = rank_fiu[f][l]
                valasztott_l = l
        
        if valasztott_l is not None:
            if valasztott_l in lany_foglalt:
                return False, [], "Ütközés: A legjobb tiltatlan élek nem alkotnak párosítást."
            parok.append((f, valasztott_l))
            lany_foglalt.add(valasztott_l)
            
    if len(parok) < min(n, m):
        return False, parok, "A kiválasztott élek nem fedik le a teljes gráfot."

    partner_f = {f: l for f, l in parok}
    partner_l = {l: f for f, l in parok}
    
    for f in range(1, n+1):
        for l in range(1, m+1):
            if f not in partner_f or l not in partner_l or partner_f[f] == l:
                continue
                
            akt_l = partner_f[f]
            akt_f = partner_l[l]
            
            rank_f_new = rank_fiu[f][l]
            rank_f_akt = rank_fiu[f][akt_l]
            rank_l_new = rank_lany[l][f]
            rank_l_akt = rank_lany[l][akt_f]
            
            if rank_f_new < rank_f_akt and rank_l_new < rank_l_akt:
                return False, parok, f"Normál blokkoló pár maradt: ({f}, {l})."
                
            if rank_f_new != INF and rank_l_new != INF and rank_f_akt != INF and rank_l_akt != INF:
                if rank_f_new > rank_f_akt and rank_l_new > rank_l_akt:
                    return False, parok, f"Inverz blokkoló pár maradt: ({f}, {l})."

    return True, parok, "Sikeres: A legjobb tiltatlan élek bistabil párosítást alkotnak!"


def verify_stable_matching(n, m, rank_fiu, rank_lany, valid):
    parok = []
    lany_foglalt = set()

    for f in range(1, n + 1):
        best_rank = INF
        valasztott_l = None
        for l in range(1, m + 1):
            if valid[f][l] and rank_fiu[f][l] < best_rank:
                best_rank = rank_fiu[f][l]
                valasztott_l = l

        if valasztott_l is not None:
            if valasztott_l in lany_foglalt:
                return False, [], "Ütközés: A legjobb tiltatlan élek nem alkotnak párosítást."
            parok.append((f, valasztott_l))
            lany_foglalt.add(valasztott_l)

    if len(parok) < min(n, m):
        return False, parok, "A kiválasztott élek nem fedik le a teljes gráfot."

    partner_f = {f: l for f, l in parok}
    partner_l = {l: f for f, l in parok}

    for f in range(1, n + 1):
        for l in range(1, m + 1):
            if f not in partner_f or l not in partner_l or partner_f[f] == l:
                continue

            akt_l = partner_f[f]
            akt_f = partner_l[l]

            rank_f_new = rank_fiu[f][l]
            rank_f_akt = rank_fiu[f][akt_l]
            rank_l_new = rank_lany[l][f]
            rank_l_akt = rank_lany[l][akt_f]

            if rank_f_new < rank_f_akt and rank_l_new < rank_l_akt:
                return False, parok, f"Blokkoló pár maradt: ({f}, {l})."

    return True, parok, "Sikeres: A legjobb tiltatlan élek stabil párosítást alkotnak!"


# ==========================================
# FŐPROGRAM
# ==========================================
def main():
    data = sys.stdin.read().split()
    if not data: return
    
    n, m = int(data[0]), int(data[1])
    idx = 2
    
    rank_fiu = {i: {j: INF for j in range(1, m+1)} for i in range(1, n+1)}
    rank_lany = {j: {i: INF for i in range(1, n+1)} for j in range(1, m+1)}
    
    for i in range(1, n+1):
        k = int(data[idx])
        idx += 1
        for rank, lany in enumerate(data[idx:idx+k]):
            rank_fiu[i][int(lany)] = rank
        idx += k
        
    for j in range(1, m+1):
        k = int(data[idx])
        idx += 1
        for rank, fiu in enumerate(data[idx:idx+k]):
            rank_lany[j][int(fiu)] = rank
        idx += k

    # --- TILTOTT ÉLEK BEOLVASÁSA ---
    F = set()
    if idx < len(data):
        f_count = int(data[idx])
        idx += 1
        for _ in range(f_count):
            F.add((int(data[idx]), int(data[idx+1])))
            idx += 2
            
    # Futás indítása
    H, valid, iteraciok = get_forbidden_edges(n, m, rank_fiu, rank_lany, F)
    is_bistable, parok, uzenet = verify_bistable_conjecture(n, m, rank_fiu, rank_lany, valid)
    
    print(f"Kezdeti tiltott élek (F): {F if F else 'Nincs'}")
    print(f"Összes megtiltható él (H): {H if H else 'Nincs'}")
    print(f"Éltiltási iterációk száma konvergenciáig: {iteraciok}")
    print("-" * 40)
    print(uzenet)
    
    if is_bistable:
        print(f"Párosítás mérete: {len(parok)}")
        for f, l in parok:
            print(f"{f} {l}")

if __name__ == '__main__':
    main()