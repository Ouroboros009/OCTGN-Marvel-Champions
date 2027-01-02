import clr
clr.AddReference('System.Web.Extensions')
from System.Web.Script.Serialization import JavaScriptSerializer

#!/usr/bin/python
# -*- coding: utf-8 -*-
def revealCardOnSetup(cName, cNumber, posX, posY, isAttachment=False, inSideDeck=False):
    if not inSideDeck:
        card = filter(lambda c: c.CardNumber == cNumber, encounterAndDiscardDeck())
        cardInEncounter = filter(lambda c: c.CardNumber == cNumber, encounterDeck())
        cardInDiscard = filter(lambda c: c.CardNumber == cNumber, encounterDiscardDeck())
    else:
        card = filter(lambda c: c.CardNumber == cNumber, sideDeck())

    if len(card) == 0:
        notify("{} card not found in encounter deck nor encounter discard!".format(cName))
    elif len(card) == 1 or inSideDeck or (len(cardInEncounter) == 0 or len(cardInDiscard) == 0):
        card[0].moveToTable(posX, posY)
        if isAttachment:
            card[0].sendToBack()
        return card[0]
    else:
        askChoice = -1
        while askChoice == -1:
            askChoice = askChoice("From which pile to you want to reveal {} card ?".format(cName), ["Encounter Pile", "Discard Pile"])
        if askChoice == 1:
            cardInEncounter[0].moveToTable(posX, posY)
            if isAttachment:
                card[0].sendToBack()
            return cardInEncounter[0]
        if askChoice == 2:
            cardInDiscard[0].moveToTable(posX, posY)
            if isAttachment:
                card[0].sendToBack()
            return cardInDiscard[0]


#------------------------------------------------------------
# Scenario setup
#------------------------------------------------------------
def revealFanmadeCardOnSetup(cName, cNumber, cOwner, posX, posY, isAttachment=False):
    """
    Same as revealCardOnSetup(), with a fallback on the card NAME when the number finds
    nothing. A fan-made set gets renumbered whenever its author reworks it: the Valkyrie
    leader cards moved from 2084xx to 2087xx when her set was merged into
    "civil_war_expansion_1_by_boomguy". revealCardOnSetup() only looks by CardNumber and
    fails quietly (one notify in the log): Shieldmaiden and Valhalla stayed in the
    encounter deck, and the player had to put them out by hand.
    The number stays the normal path - it tells two cards with the same name apart; the
    NAME + OWNER pair is only a safety net, since a fan-made set keeps its card names and
    its set code when it is renumbered.
    Origine : Merlin - leaders fanmade de Boomguy, renumerotation de septembre 2026.
    """
    card = filter(lambda c: c.CardNumber == cNumber, encounterAndDiscardDeck())
    if len(card) == 0:
        card = filter(lambda c: c.Name == cName and c.Owner == cOwner, encounterAndDiscardDeck())
    if len(card) == 0:
        notify("{} card not found in encounter deck nor encounter discard!".format(cName))
        return None
    card[0].moveToTable(posX, posY)
    if isAttachment:
        card[0].sendToBack()
    return card[0]


capturedTraits = ("armor", "item", "location", "persona", "tech", "vehicle", "weapon")

def capturedDeckSetup():
    """
    Escape the Church (Guardians of The Flarking Galaxy), main scheme 1A,
    Setup: "Each player sets aside each ally, ARMOR, ITEM, LOCATION, PERSONA,
    TECH, VEHICLE and WEAPON in their deck into a CAPTURED deck." Called on each
    player's client by startGame(), before the opening hand is drawn.
    The CAPTURED deck is the player's own Side Deck pile, hidden and shuffled
    since cards are taken from its top. If a mc4db side deck already sits there,
    the Special pile is used when it is free.
    Traits are compared whole ("Weapon X" is not "Weapon"); some sets write
    them between brackets.
    Origine : Merlin - scenario Escape the Church (2026-12-20).
    """
    mute()
    captured = []
    for c in me.piles["Deck"]:
        traits = [t.strip().lower() for t in re.sub(r"[\[\]]", "", c.properties["Attribute"] or "").split(".")]
        if c.Type == "ally" or len([t for t in traits if t in capturedTraits]) > 0:
            captured.append(c)
    pile = me.piles["Side Deck"]
    if len(pile) > 0 and len(me.piles["Special"]) == 0:
        pile = me.piles["Special"]
    if len(pile) > 0:
        notify("Escape the Church: {}'s {} pile already holds cards, they are mixed with the CAPTURED deck.".format(me, pile.name))
    pile.visibility = "none"
    for c in captured:
        c.moveTo(pile)
    showGroup(pile)
    if len(pile) > 0:
        shuffle(pile, silence = True)
    notify("{} sets {} card(s) aside as their CAPTURED deck ({} pile).".format(me, len(captured), pile.name))


def gardenerReclaim(x, y):
    """
    The Gardener (II), When Revealed: "Search the encounter deck and discard
    pile for the Reclaim the Green side scheme and reveal it. If it is already in
    play, resolve its When Defeated effect", which reads "Each player reveals
    the top card of the GROOT deck." Called by villainSetup().
    Origine : Merlin - scenario The Gardener (2026-12-20).
    """
    update()
    if len(filter(lambda c: c.isFaceUp and c.CardNumber == "502112", table)) > 0:
        notify("The Gardener (II): Reclaim the Green is already in play, each player reveals the top card of the Groot deck.")
        gardenerRevealAll()
        return
    # Side schemes already in play may hold the spot right of the main scheme.
    while len(filter(lambda c: c.position == (x, y), table)) > 0:
        x += 100
    if revealFanmadeCardOnSetup("Reclaim the Green", "502112", "the_gardener_by_justatuna", x, y) is not None:
        notify("The Gardener (II): Reclaim the Green is revealed.")
        shuffle(encounterDeck(), silence = True)


def gardenerPlayers():
    """
    The players in turn order, starting with the first player.
    Origine : Merlin - scenario The Gardener (2026-12-20).
    """
    ids = [num(i) for i in JavaScriptSerializer().DeserializeObject(getGlobalVariable("playerList"))]
    if len(ids) != len(getPlayers()):
        return list(getPlayers())
    first = num(getGlobalVariable("firstPlayer"))
    return [Player(i) for i in ids[first:] + ids[:first]]


def gardenerRevealAll():
    """
    "Each player reveals the top card of the GROOT deck." Returns the players who
    could not, the deck being too short. Cards are laid out by revealGroot() next
    to the Groot Deck card, and the log says who revealed which one.
    Origine : Merlin - scenario The Gardener (2026-12-20).
    """
    order = gardenerPlayers()
    markers = filter(lambda c: c.Type == "groot_deck", table)
    if len(markers) == 0:
        notify("The Groot Deck card is not on the table: reveal these cards from the Special pile by hand.")
        return []
    # Counted first: the reveals may run on another client (revealGroot()).
    available = len(specialDeck())
    for p in order[:available]:
        revealGroot(markers[0], 0, 0, p)
        update()
    return order[available:]


def gardenerGrootInvasion():
    """
    Groot Invasion (1B), When Revealed: "Each player reveals the top card of the
    GROOT deck." Called by revealHide() when the scheme is flipped to 1B.
    Skipped once a Flora Sapling is in play, so that flipping the scheme back and
    forth does not reveal more of them.
    Origine : Merlin - scenario The Gardener (2026-12-20).
    """
    if len(filter(lambda c: c.CardNumber == "502117", table)) > 0:
        return
    gardenerRevealAll()


def gardenerNextScheme():
    """
    The Gardener: next main scheme stage. Branching Path (2B) has the players
    vote, then advance to one of two stages 3A, where the generic code always
    takes the next card number (Confront the Root), and would go on from there to
    the other one. Then resolves the When Revealed of the stage 3A reached.
    Origine : Merlin - scenario The Gardener (2026-12-20).
    """
    current = filter(lambda c: c.Type == "main_scheme", table)
    if len(current) == 0:
        return
    current = current[0]
    stage = num(current.CardNumber[:-1])
    if stage >= 502106:
        whisper("{} is the last stage of the main scheme.".format(current.Name))
        return
    target = stage + 1
    if stage == 502105:
        choice = askChoice("Branching Path: what did the players vote for? (The first player's vote breaks ties.)", ["Defend Knowhere", "Confront the Gardener"])
        if choice == 0:
            return
        target = 502107 if choice == 1 else 502106
    cards = filter(lambda c: num(c.CardNumber[:-1]) == target, mainSchemeDeck())
    if len(cards) == 0:
        notify("The next main scheme stage was not found in the Scheme pile.")
        return
    x, y = current.position
    acceleration = current.markers[AccelerationMarker]
    current.moveToBottom(removedFromGameDeck())
    cards[0].moveToTable(x, y)
    cards[0].anchor = False
    cards[0].markers[AccelerationMarker] = acceleration
    notify("{} advances scheme to '{}'".format(me, cards[0]))

    if target == 502107:
        # Leaf No Survivors (3A): "Each player reveals the top card of the GROOT
        # deck. Each player who cannot deals themselves a facedown encounter card."
        for p in gardenerRevealAll():
            dealFacedownEncounter(playerX(playerID(p)), p, "Leaf No Survivors")
            update()
    elif target == 502106:
        # Confront the Root (3A): "Each player draws 1 card. (The first player
        # draws 1 additional card.)"
        for i, p in enumerate(gardenerPlayers()):
            remoteCall(p, "drawMany", [p.piles['Deck'], 2 if i == 0 else 1, False])
        notify("Confront the Root: each player draws 1 card, the first player draws 2.")


def magusSetup():
    """
    The Magus (Guardians of The Flarking Galaxy), main scheme 1A, Setup: "Find
    Cathedral and reveal it. Discard the top 2[per_hero] cards of the encounter
    deck." Called by loadVillain() after getSetupCards(), so that the Milano is
    already in play and cannot be one of the discarded cards.
    Origine : Merlin - scenario The Magus (2026-12-20).
    """
    update()
    msCard = filter(lambda c: c.Type == "main_scheme", table)
    msX, msY = msCard[0].position if len(msCard) > 0 else tableLocations['mainScheme']
    revealFanmadeCardOnSetup("Cathedral", "502167", "the_magus_by_justatuna", msX + 100, msY)
    discarded = []
    while len(encounterDeck()) > 0 and len(discarded) < 2 * len(getPlayers()):
        card = encounterDeck().top()
        card.moveTo(encounterDiscardDeck())
        discarded.append(card.Name)
    notify("The Magus: {} discarded from the encounter deck.".format(", ".join(discarded)))


def warbringerSetup():
    """
    Warbringer (Guardians of The Flarking Galaxy), main scheme 1B, When
    Revealed: "Reveal the Blockade side scheme and exhaust the Milano. In expert
    mode, deal each player a facedown encounter card and deal 1 damage to the
    Milano." Called by loadVillain() after getSetupCards(), which puts the
    Milano into play. The expert facedown cards are dealt later, when the game
    starts: see dealFacedownEncounter().
    Origine : Merlin - scenario Warbringer, effet de la 1B (2026-12-20).
    """
    update()
    msCard = filter(lambda c: c.Type == "main_scheme", table)
    msX, msY = msCard[0].position if len(msCard) > 0 else tableLocations['mainScheme']
    revealFanmadeCardOnSetup("Blockade", "502124", "warbringer_by_justatuna", msX + 100, msY)
    milano = filter(lambda c: c.CardNumber == "502171", table)
    if len(milano) == 0:
        notify("Warbringer: the Milano is not in play, exhaust it by hand.")
    else:
        milano[0].orientation = Rot90
        if getGlobalVariable("difficulty") == "1":
            milano[0].markers[DamageMarker] += 1
    notify("Warbringer: main scheme 1B is already resolved (Blockade revealed, Milano exhausted).")


def dealFacedownEncounter(x = None, who = None, source = "Warbringer"):
    """
    Deals one facedown encounter card to a player; the encounter deck's
    controller makes the move. Used by Warbringer 1B in expert mode (called on
    each player's client by startGame(), once that player's obligation is in the
    encounter deck) and by The Gardener's Leaf No Survivors (3A).
    Origine : Merlin - scenario Warbringer, effet de la 1B (2026-12-20).
    """
    mute()
    if who is None:
        x, who = playerX(playerID(me)), me
    deck = encounterDeck()
    if deck.controller != me:
        remoteCall(deck.controller, "dealFacedownEncounter", [x, who, source])
        return
    if len(deck) == 0:
        return
    card = deck.top()
    card.moveToTable(x, 0, True)
    if who != me:
        card.controller = who
    notify("{}: {} is dealt a facedown encounter card.".format(source, who))


def scenarioSetup(group=table, x = 0, y = 0):
    # Global Variables
    gameDifficulty = getGlobalVariable("difficulty")
    vName = getGlobalVariable("villainSetup")

    # Civil War expansion takes scenario customization a step further by allowing players to mix and match different leaders with different main schemes
    cw_Side = getGlobalVariable("CW_Side")
    notify("{} is the CW Side".format(cw_Side))
    if cw_Side <> "":
        setupChoice = askChoice("How do you to setup the main scheme deck ?", ["Give me the default one", "Surprise me! (Random)"])
        if cw_Side == "registration":
            mainScheme_Stage1 = ["56063a", "56096a", "56121a", "56122a", "57005a"]
            mainScheme_Stage2 = ["56064a", "56097a", "56123a", "56124a", "57006a"]
        elif cw_Side == "resistance":
            mainScheme_Stage1 = ["56141a", "56172a", "56199a", "56200a", "57044a"]
            mainScheme_Stage2 = ["56142a", "56173a", "56201a", "56202a", "57045a"]
        if setupChoice == 0:
            deleteAllSharedCards()
            return
        if setupChoice == 1:
            for c in mainSchemeDeck():
                if vName == "Iron Man" and c.CardNumber not in ["56063a", "56064a"]:
                    c.delete()
                elif vName == "Captain Marvel" and c.CardNumber not in ["56096a", "56097a"]:
                    c.delete()
                elif vName == "Captain America" and c.CardNumber not in ["56141a", "56142a"]:
                    c.delete()
                elif vName == "Spider-Woman" and c.CardNumber not in ["56172a", "56173a"]:
                    c.delete()
                elif vName == "She-Hulk" and c.CardNumber not in ["57005a", "57006a"]:
                    c.delete()
                elif vName == "Vision" and c.CardNumber not in ["57044a", "57045a"]:
                    c.delete()
        if setupChoice == 2:
            rndStage1 = rnd(0, len(mainScheme_Stage1) - 1)
            rndStage2 = rnd(0, len(mainScheme_Stage2) - 1)
            for c in mainSchemeDeck():
                if c.CardNumber not in [mainScheme_Stage1[rndStage1], mainScheme_Stage2[rndStage2]]:
                    c.delete()

    # Move cards from Villain Deck to Encounter and Scheme Decks
    villainCards = sorted(filter(lambda card: (card.Type == "villain" or card.Type == "leader"), villainDeck()), key=lambda c: c.CardNumber)
    mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.CardNumber)
    villainEnvCards = sorted(filter(lambda card: card.Type == "environment", encounterDeck()))
    villainAttCards = sorted(filter(lambda card: card.Type == "attachment", encounterDeck()))

    if vName == 'The Wrecking Crew':
        # If we loaded the encounter deck - add the first main scheme card to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainSchemeCentered'][0], tableLocations['mainSchemeCentered'][1])
        for idx, c in enumerate(villainCards):
            c.moveToTable(villainX(4, idx), tableLocations['villain'][1])
            if idx == 0:
                c.highlight = ActiveColour
        ssCards = sorted(filter(lambda card: card.Type == "side_scheme", encounterDeck()), key=lambda c: c.CardNumber)
        for idx, c in enumerate(ssCards):
            c.moveToTable(villainX(4,idx)-10, tableLocations['villain'][1]+100)

    elif vName == "Red Skull":
        for c in filter(lambda card: card.Type == "side_scheme", encounterDeck()):
            c.moveTo(sideDeck())
        showGroup(sideDeck(), True)
        showGroup(sideDeckDiscard(), False)
        showGroup(removedFromGameDeck(), False)
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        # Side Deck card under the main scheme: double-click it to put the top
        # card of the side-scheme deck into play (see revealSideScheme, actions.py).
        # Origine : Merlin - deck des manigances annexes de Red Skull (2026-12-20).
        table.create(sideDeckCardId, tableLocations['mainScheme'][0], tableLocations['mainScheme'][1] + 68, 1, True)

    elif vName == 'Tower Defense':
        vCardsProxima = villainCards[0:2]
        vCardsCorvus = villainCards[2:]
        vCardsProxima[0].moveToTable(villainX(2,0), tableLocations['villain'][1])
        vCardsCorvus[0].moveToTable(villainX(2,1), tableLocations['villain'][1])
        villainEnvCards[0].moveToTable(villainX(1,0), tableLocations['villain'][1])
        villainAttCards[0].moveToTable(villainX(2,1)-90, tableLocations['villain'][1]+75)

        for idx, c in enumerate(sorted(mainSchemeCards)):
            c.moveToTable(villainX(2,idx)-10, tableLocations['villain'][1]+100)

    elif vName == "Thanos":
        showGroup(specialDeckDiscard(), False)
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])

    elif vName == "Hela":
        sideDeck().visibility = "all"
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])

    elif vName == 'Loki':
        showGroup(specialDeck(), True)
        showGroup(specialDeckDiscard(), False)
        # If we loaded the encounter deck - add the first main scheme card to the table
        sorted(mainSchemeCards)[0].moveToTable(tableLocations['mainScheme'][0],tableLocations['mainScheme'][1])
        randomLoki = rnd(0, 4) # Returns a random INTEGER value and use it to choose which Loki will be loaded
        villainCards[randomLoki].moveToTable(villainX(1,0),tableLocations['villain'][1])

    elif vName == 'Sinister Six':
        for idx, c in enumerate(villainCards):
            c.moveToTable(villainX(6,idx),tableLocations['villain'][1])
        loop = 6 - (1 + len(players))
        while loop > 0:
            vCardsOnTable = filter(lambda card: card.Type == "villain" and card.alternate == "", table)
            randomVillain = rnd(0, len(vCardsOnTable) - 1)
            vCardsOnTable[randomVillain].alternate = "b"
            clearMarker(vCardsOnTable[randomVillain], x = 0, y = 0)
            loop -= 1

        # If we loaded the encounter deck - add the first main scheme card to the table
        sorted(mainSchemeCards)[0].moveToTable(tableLocations['mainSchemeCentered'][0]-100,tableLocations['villain'][1]+100)

    elif vName == 'Mansion Attack':
        # If we loaded the encounter deck - add the first main scheme card to the table
        sorted(mainSchemeCards)[0].moveToTable(tableLocations['mainScheme'][0],tableLocations['mainScheme'][1])
        randomVillain = rnd(0, 3) # Returns a random INTEGER value and use it to choose which Loki will be loaded
        villainCards[randomVillain].moveToTable(villainX(1,0),tableLocations['villain'][1])
        if gameDifficulty == "1":
            villainCards[randomVillain].alternate = "b"

    elif vName == "Magneto":
        sideDeck().visibility = "all"
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])

    elif vName == 'MaGog':
        # If we loaded the encounter deck - add the first main scheme card to the table
        sorted(mainSchemeCards)[0].moveToTable(tableLocations['mainScheme'][0],tableLocations['mainScheme'][1])
        randomVillain = rnd(0, 3) # Returns a random INTEGER value and use it to choose which Loki will be loaded
        villainCards[0].moveToTable(villainX(1,0),tableLocations['villain'][1])
        if gameDifficulty == "1":
            villainCards[0].alternate = "b"

    elif vName == "Spiral":
        recommendedEncounter(encounterDeck(), villainName='Spiral')
        showGroup(sideDeck(), False)
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])

    elif vName == "Mojo":
        recommendedEncounter(sideDeck(), villainName='Mojo')
        showGroup(sideDeck(), False)
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])

    elif vName == "Morlock Siege":
        villainDeck().visibility = "none"
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCard = villainDeck().random()
        villainCard.moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard = revealCardOnSetup("Routed", "40081a", tableLocations['environment'][0], tableLocations['environment'][1])
        if gameDifficulty == "1":
            villainCard.alternate = "b"
            envCard.alternate = "b"

    elif vName == "On the Run":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCard = villainDeck().random()
        villainCard.moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard = revealCardOnSetup("Hope's Captor", "40105a", tableLocations['environment'][0], tableLocations['environment'][1])
        if gameDifficulty == "1":
            villainCard.alternate = "b"
        revealedVilName = villainCard.Name
        for c in encounterDeck():
            if c.Name == revealedVilName:
                c.moveTo(removedFromGameDeck())
        for c in villainDeck():
            c.moveTo(removedFromGameDeck())

    elif vName == "Juggernaut":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        villainCards[0].markers[AllPurposeMarker] += 1
        tough(villainCards[0], 0, 0)
        revealCardOnSetup("Juggernaut's Helmet", "40122a", villainX(1, 0)-35, tableLocations['villain'][1]+5, isAttachment=True)
        revealCardOnSetup("Hope Summers", "40130", 0, 0, isAttachment=False, inSideDeck=True)

    elif vName == "Mister Sinister":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealCardOnSetup("Hope Summers", "40130", 0, 0, isAttachment=False, inSideDeck=True)
        msCards = sorted(filter(lambda card: card.Type == "main_scheme" and card.Stage == "2", mainSchemeDeck()), key=lambda c: c.CardNumber)
        if len(msCards) > 0:
            randomScheme = rnd(0, len(msCards)-1)
            msCards[randomScheme].moveTo(removedFromGameDeck())

    elif vName == "Stryfe":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealCardOnSetup("Hope Summers", "40130", 0, 0, isAttachment=False, inSideDeck=True)
        revealCardOnSetup("Stryfe's Grasp", "40168a", tableLocations['sideScheme'][0], tableLocations['sideScheme'][1])

    elif vName == "Four Horsemen":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        loop = 4
        while loop > 0:
            villainCard = villainDeck().random()
            villainCard.moveToTable(villainX(4, loop-1), tableLocations['villain'][1])
            if gameDifficulty == "1":
                villainCard.alternate = "b"
            loop -= 1

        # If we loaded the encounter deck - add the first main scheme card to the table
        sorted(mainSchemeCards)[0].moveToTable(tableLocations['mainSchemeCentered'][0]-100,tableLocations['villain'][1]+100)

    elif vName == "Apocalypse":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        if gameDifficulty == "0":
            villainCards[0].alternate = "b"        

    elif vName == "Batroc":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        if gameDifficulty == "1":
            villainCards[0].alternate = "b"
        envCard = revealCardOnSetup("Alert Level", "50090a", tableLocations['environment'][0], tableLocations['environment'][1])
        if gameDifficulty == "1":
            envCard.markers[ThreatMarker] += 2 * len(players)
        sideDeck().visibility = "all"

    elif vName == "M.O.D.O.K.":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        if gameDifficulty == "1":
            villainCards[0].alternate = "b"
        # Shuffle Holding Cell cards then put into play next to main scheme.
        shuffle(sideDeck())
        for c in sideDeck():
            c.moveToTable(tableLocations['mainScheme'][0]+100, tableLocations['mainScheme'][1])
        for c in encounterDeck():
            if c.Type == "environment" and c.Attribute.find("Adaptoid.") != -1:
                c.moveTo(sideDeck())
        shuffle(sideDeck())
        envCardCount = 0
        shift = 0
        while envCardCount <= int(gameDifficulty):
            envCard = sideDeck().top()
            envCard.moveToTable(tableLocations['environment'][0]+shift, tableLocations['environment'][1])
            shift -= 70
            envCardCount += 1

        # Adaptoid engaged with each player
        minionCard = filter(lambda card: card.CardNumber == "50113", encounterDeck())
        for i in range(0, len(getPlayers())):
            minionCard[i].moveToTable(playerX(i), 0)

    elif vName == "Thunderbolts":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        if gameDifficulty == "1":
            villainCards[0].alternate = "b"
        envCard = revealCardOnSetup("Justice, Like Lightning", "50131a", tableLocations['environment'][0], tableLocations['environment'][1])
        envCard.alternate = "b"
        for c in encounterDeck():
            if c.Type == "minion" and c.Attribute.find("Elite.") != -1 and c.Attribute.find("Thunderbolt.") != -1:
                c.moveTo(sideDeck())
        shuffle(sideDeck())
        # Thunderbolt minion engaged with each player and the last one attached to environment
        for i in range(0, len(getPlayers())):
            minionCard = sideDeck().top()
            minionCard.moveToTable(playerX(i), 0)
            if gameDifficulty == "1":
                tough(minionCard, 0, 0)
        minionCard = sideDeck().top()
        minionCard.moveToTable(tableLocations['environment'][0]+15, tableLocations['environment'][1]+15)
        if gameDifficulty == "1":
            tough(minionCard, 0, 0)

    elif vName == "Baron Zemo":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        execCard = revealCardOnSetup("Chief Medical Officer", "50181a", tableLocations['mainScheme'][0]+280, tableLocations['mainScheme'][1])
        execCard.markers[AllPurposeMarker] += 2
        execCard = revealCardOnSetup("Chief Surveillance Officer", "50182a", tableLocations['mainScheme'][0]+350, tableLocations['mainScheme'][1])
        execCard.markers[AllPurposeMarker] += 2
        execCard = revealCardOnSetup("Chief Tactical Officer", "50183a", tableLocations['mainScheme'][0]+420, tableLocations['mainScheme'][1])
        execCard.markers[AllPurposeMarker] += 2
        evidMeansCards = sorted(filter(lambda card: card.Type == "evidence_means", sideDeck()), key=lambda c: c.CardNumber)
        evidMotiveCards = sorted(filter(lambda card: card.Type == "evidence_motive", sideDeck()), key=lambda c: c.CardNumber)
        evidOppCards = sorted(filter(lambda card: card.Type == "evidence_opportunity", sideDeck()), key=lambda c: c.CardNumber)
        if len(evidMeansCards) > 0:
            cardRnd = rnd(0, len(evidMeansCards)-1)
            evidMeansCards[cardRnd].moveTo(shared.piles['Temporary'])
        if len(evidMotiveCards) > 0:
            cardRnd = rnd(0, len(evidMotiveCards)-1)
            evidMotiveCards[cardRnd].moveTo(shared.piles['Temporary'])
        if len(evidOppCards) > 0:
            cardRnd = rnd(0, len(evidOppCards)-1)
            evidOppCards[cardRnd].moveTo(shared.piles['Temporary'])
        shared.piles['Temporary'].visibility = "none"
        shared.piles['Temporary'].collapsed = False
        shuffle(sideDeck())

    elif vName == "God of Lies":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0] + 80, tableLocations['mainScheme'][1])
        mainSchemeCards[1].moveToTable(tableLocations['mainScheme'][0] + 180, tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        
        # Put a rondom Avatar of Loki villain into play.
        vCards = sorted(filter(lambda card: card.Type == "villain", villainDeck()), key=lambda c: c.CardNumber)
        randomLoki = rnd(0, len(vCards)-1)
        vCards[randomLoki].moveToTable(villainX(1, 0) + 80, tableLocations['villain'][1])
        
        # Put each Synergy cards into play.
        synergyCards = sorted(filter(lambda card: card.Attribute == "Synergy.", encounterDeck()), key=lambda c: c.CardNumber)
        synergyX = tableLocations['villain'][0] - 240
        synergyY = tableLocations['villain'][1]
        for c in synergyCards:
           synergyX = synergyX - 70
           c.moveToTable(synergyX, synergyY)
        
        # In standard mode, set the Intense Focus attachment aside. In expert mode, attach it to the [[Avatar of Loki]] villain in play
        if gameDifficulty == "1":
            revealCardOnSetup("Intense Focus", "55034a", tableLocations['villain'][0]-55, tableLocations['villain'][1]+15, isAttachment=True, inSideDeck=True)
            vCardOnTable = sorted(filter(lambda card: card.Type == "villain" and card.Attribute == "Avatar of Loki.", table), reverse=True)
            for c in vCardOnTable:
                addMarker(c, 0, 0, 17 * len(getPlayers()))

    elif vName == "Iron Man":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealCardOnSetup("Stark Tower", "56072", tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])
        attCards = filter(lambda card: card.Type == "attachment" and card.Owner == "iron_man_leader", encounterDeck())
        x = -50
        for c in attCards:
            revealCardOnSetup(c.Name, c.CardNumber, tableLocations['villain'][0] + x, tableLocations['villain'][1] + 100)
            x = x + 20

    elif vName == "Captain Marvel":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealCardOnSetup("Alpha Flight Station", "56104", tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])
        revealCardOnSetup("Energy Channel", "56098", tableLocations['environment'][0], tableLocations['environment'][1])

    elif vName == "Captain America":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealCardOnSetup("Fearless Determination", "56149", tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])
        revealCardOnSetup("Cap's Shield", "56143", tableLocations['environment'][0], tableLocations['environment'][1])

    elif vName == "Spider-Woman":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealCardOnSetup("Self-propelled Glide", "56179", tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])
        revealCardOnSetup("Finesse", "56174", tableLocations['environment'][0], tableLocations['environment'][1])

    elif vName == "She-Hulk":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealCardOnSetup("Legal Practice", "57012", tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])
        revealCardOnSetup("Superhuman Strength", "57007", tableLocations['environment'][0], tableLocations['environment'][1])

    elif vName == "Vision":
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealCardOnSetup("Get Through", "57054", tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])
        revealCardOnSetup("Dense", "57046a", tableLocations['environment'][0], tableLocations['environment'][1])

    #------------------------------------------------------------
    # Fear No Evil - five scenarios split from their villain (see nbUnderling
    # in loadVillain.py), so villainCards[0] is whichever Underling villain the
    # player chose, already the correct set.
    # vName is the scenario's OCTGN card name, a display name like the official
    # sets above ('Art Museum Heist'). The generator used to emit the internal
    # slug there ('art_museum_heist_by_ffg'), which showed up as-is in the
    # scenario picker and sorted under the slug's first letter - fixed on the
    # generator side, so these blocks now match display names like every
    # official block in this function. Owner keeps the slug: it stays the key
    # for everything set-related (createCardsFromSet, campaignEncounter,
    # underlingVillainSetup).
    # Origine : Merlin - mise en place cablee en dur pour Fear No Evil (2026).
    #------------------------------------------------------------
    elif vName == 'Art Museum Heist':
        # Setup: "Find this encounter set's 4 Art attachments and attach 1 at
        # random to the villain. Shuffle the other 3 into the encounter deck."
        # The other 3 are left in the Encounter deck as-is: the unconditional
        # shuffle(encounterDeck()) below covers that half of the instruction.
        # The default (non-alternate) face of this card only carries the
        # "Contents"/"Setup" reference text, with no Threat value at all - the
        # real playable Stage 1 side is its "b" alternate. NOT flipped here
        # on purpose (2026-08-26, reverting an earlier attempt): the official
        # Rhino scenario has the exact same split ("The Break-In!", Core Set)
        # and is never flipped by script either - its own Setup text reads
        # "Advance to stage 1B", left for the player to do via the normal
        # Reveal action (revealHide() in actions.py), which also runs
        # placeThreatOnScheme() for them. Scripting the flip here would be an
        # inconsistency with that established convention, not a fix.
        # Origine : Merlin - voir la fiche de tracabilite pour le detail.
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        underlingCard = initialUnderlingCard(villainCards)
        underlingCard.moveToTable(villainX(1, 0), tableLocations['villain'][1])
        underlingVillainSetup([underlingCard])
        artCards = filter(lambda card: card.Attribute.find("Art.") != -1, encounterDeck())
        randomArt = rnd(0, len(artCards) - 1)
        artCards[randomArt].moveToTable(villainX(1, 0) - 35, tableLocations['villain'][1] + 5)
        artCards[randomArt].sendToBack()

    elif vName == 'The Getaway':
        # Setup: "Place 1 speed counter here (2 counters instead in expert mode).
        # Attach the Out Front attachment (129A) to the villain." Speed counters
        # are tracked with AllPurposeMarker: addMarker() would put them on Threat
        # instead, since the card is a main_scheme (see isScheme() in addMarker()).
        # Default face is the "Contents"/"Setup" reference side, no Threat value -
        # left un-flipped on purpose, see Art Museum Heist above (matches the
        # official Rhino convention: the player reveals it themselves).
        # Origine : Merlin - voir la fiche de tracabilite pour le detail.
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        underlingCard = initialUnderlingCard(villainCards)
        underlingCard.moveToTable(villainX(1, 0), tableLocations['villain'][1])
        underlingVillainSetup([underlingCard])
        mainSchemeCards[0].markers[AllPurposeMarker] += 2 if gameDifficulty == "1" else 1
        revealCardOnSetup("Out Front", "60129a", villainX(1, 0) - 35, tableLocations['villain'][1] + 5, isAttachment=True)

    elif vName == 'Protection Racket':
        # Setup ("manigance multiple") : this scenario has no single shared main
        # scheme. Each player has THEIR OWN main scheme card (5 different shops,
        # same stats, different ability) in their own play area ; unused shops
        # go out of play, per "Set each unused main scheme aside, out of play."
        # The card differentiates standard (players choose) from expert
        # (random) ; there is no per-player choice dialog during setup here, so
        # both modes get a random, distinct shop per player - players can still
        # swap face-up cards on the table by hand before starting, same tradeoff
        # already accepted elsewhere in this function for flavor-only randomness
        # (Loki's Avatar, Kang, Thunderbolts).
        # Each assigned card is placed on its default face (1A), NOT flipped to
        # its "b" alternate (the shop's real name/ability/Threat) - reverted
        # 2026-08-26, see Art Museum Heist above: matches the official Rhino
        # convention of leaving the reveal (and its threat init) to the
        # player's own Reveal action, even though this card's own Setup text
        # explicitly says "...flips it to its 1B side" (Rhino's does too).
        # Origine : Merlin - voir la fiche de tracabilite pour le detail.
        underlingCard = initialUnderlingCard(villainCards)
        underlingCard.moveToTable(villainX(1, 0), tableLocations['villain'][1])
        underlingVillainSetup([underlingCard])
        unassignedSchemes = list(mainSchemeCards)
        for i in range(0, min(len(getPlayers()), len(unassignedSchemes))):
            randomScheme = rnd(0, len(unassignedSchemes) - 1)
            chosenScheme = unassignedSchemes.pop(randomScheme)
            chosenScheme.moveToTable(playerX(i), 0)
        for c in unassignedSchemes:
            c.moveTo(removedFromGameDeck())

    elif vName == 'The Raft Breakout':
        # Setup: "Attach Master Key to the villain. Each player discards cards
        # from the encounter deck until they discard a Prisoner minion and
        # reveal that minion." Actually simulated (2026-08-26, was previously
        # approximated as a random pick with no real discard - see the fiche
        # de tracabilite): the deck is shuffled here, ahead of this function's
        # own end-of-setup shuffle, so discarding "from the top" is still a
        # fair random draw ; then each player discards cards one at a time to
        # the Encounter discard pile until a Prisoner minion comes up, which
        # is revealed to that player instead of being discarded.
        # Default face is the "Contents"/"Setup" reference side, no Threat value -
        # left un-flipped on purpose, see Art Museum Heist above (matches the
        # official Rhino convention: the player reveals it themselves).
        # Origine : Merlin - voir la fiche de tracabilite pour le detail.
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        underlingCard = initialUnderlingCard(villainCards)
        underlingCard.moveToTable(villainX(1, 0), tableLocations['villain'][1])
        underlingVillainSetup([underlingCard])
        revealCardOnSetup("Master Key", "60143", villainX(1, 0) - 35, tableLocations['villain'][1] + 5, isAttachment=True)
        shuffle(encounterDeck())
        for i in range(0, len(getPlayers())):
            prisonerFound = False
            while len(encounterDeck()) > 0 and not prisonerFound:
                drawnCard = encounterDeck().top()
                if drawnCard.Attribute.find("Prisoner.") != -1:
                    drawnCard.moveToTable(playerX(i), 0)
                    prisonerFound = True
                else:
                    drawnCard.moveTo(encounterDiscardDeck())

    elif vName == 'Stop The Presses!':
        # Setup: "Put the Daily Bugle environment into play. Each player puts a
        # random Daily Bugle support from this encounter set into play under their
        # control. Remove each remaining Daily Bugle support from the game."
        # Default face is the "Contents"/"Setup" reference side, no Threat value -
        # left un-flipped on purpose, see Art Museum Heist above (matches the
        # official Rhino convention: the player reveals it themselves).
        # Origine : Merlin - voir la fiche de tracabilite pour le detail.
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        underlingCard = initialUnderlingCard(villainCards)
        underlingCard.moveToTable(villainX(1, 0), tableLocations['villain'][1])
        underlingVillainSetup([underlingCard])
        revealCardOnSetup("Daily Bugle", "60152", tableLocations['environment'][0], tableLocations['environment'][1])
        bugleCards = filter(lambda card: card.Attribute.find("Daily Bugle.") != -1, encounterDeck())
        for i in range(0, min(len(getPlayers()), len(bugleCards))):
            randomBugle = rnd(0, len(bugleCards) - 1)
            bugleCards.pop(randomBugle).moveToTable(playerX(i), 0)
        for c in bugleCards:
            c.moveTo(removedFromGameDeck())

    elif vName == 'Kingpin':
        # Kingpin is NOT a single card with Standard/Expert alternate faces
        # like other villains (Rhino, Batroc...): it is two separate card
        # entities, one per difficulty, each with its own two internal
        # stages - 60159 (stages A1/A2) for Standard, 60160 (stages B1/B2)
        # for Expert. Neither entity carries a Standard/Expert property in
        # set.xml (checked), so villainCards[0] (sorted by CardNumber) would
        # always resolve to 60159 regardless of gameDifficulty - the generic
        # else branch below cannot be trusted here, unlike the rest of Fear
        # No Evil. Its own extra setup step (nemesis reveal vs. Underling
        # swap on a title clash) stays NOT automated - left for the table to
        # resolve by hand, see the fiche de tracabilite for why.
        # The King's Gambit's own default face is likewise a "Contents"/"Setup"
        # reference side with no Threat value - the real playable Stage 1B
        # side is its "b" alternate, left un-flipped on purpose (2026-08-26,
        # reverting an earlier attempt): matches the official Rhino
        # convention (see Art Museum Heist above), the player reveals it
        # themselves via the normal Reveal action. Its "When Revealed: Put
        # Public Support into play, LOW side faceup" text IS cabled below
        # regardless of that flip - a named card entering play at setup is
        # its own thing, same convention as Batroc/Thunderbolts elsewhere in
        # this function. LOW is Public Support's default (non-alternate)
        # face, per set.xml (Attribute "Low." there, "High." on its "b").
        # Origine : Merlin - voir la fiche de tracabilite pour le detail.
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        revealCardOnSetup("Public Support", "60163a", tableLocations['environment'][0], tableLocations['environment'][1])
        if gameDifficulty == "1":
            kingpinCard = filter(lambda card: card.CardNumber == "60160a", villainCards)
        else:
            kingpinCard = filter(lambda card: card.CardNumber == "60159a", villainCards)
        kingpinCard[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])

    # Shadows in the Night (Shadowland). Main scheme 1A, Setup: "Put each The
    # Streets Below environment into play. Set the Dark Protege encounter set
    # aside. Choose 1 random villain from that set and reveal its side A,
    # then shuffle each card linked to that villain into the encounter deck."
    # Side A in both modes (the expert bonus is on the main schemes: +1 SCH
    # and +3 hit points per player). Two environments: 65003 carries the
    # Villain Position trait, 65004 the Hero Position one (rulebook p. 8).
    # Origine : Merlin - scenario Shadows in the Night (Shadowland), 2026-12-18.
    elif vName == 'Shadows in the Night':
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        chosen = darkProtegeSetup(villainCards)
        if chosen is not None:
            chosen.moveToTable(villainX(1, 0), tableLocations['villain'][1])
            chosen.alternate = ""
            update()
            chosen.markers[HealthMarker] = darkProtegeHP(chosen)
            notify("Shadows in the Night: the Dark Protege villain is {}.".format(chosen.Name))
        revealCardOnSetup("The Streets Below (Villain Position)", "65003a", tableLocations['environment'][0], tableLocations['environment'][1])
        revealCardOnSetup("The Streets Below (Hero Position)", "65004a", tableLocations['environment'][0] - 100, tableLocations['environment'][1])

    # Shadow Labyrinth (Shadowland). Main scheme 1A, Setup: "Create the trap
    # deck (see rulebook, p. 12). Set the Dark Protege encounter set aside.
    # Choose 1 random villain from that set, then shuffle each card linked to
    # that villain into the encounter deck (keep the chosen villain set
    # aside)." 1B, When Revealed: "Place 10[per_hero] passage counters on
    # Shifting Corridors (7[per_hero] instead in expert mode)."
    # - The villain is Shifting Corridors (infinite hit points, rulebook p. 13),
    #   not villainCards[0]: the six Dark Protege villains sort before it.
    # - Trap deck (rulebook p. 12): every Trap! card of the encounter deck (the
    #   seven Deadly Contraptions treacheries and Whisper in the Dark, plus any
    #   Trap! card of another modular set), shuffled into the shared Special
    #   pile; its discard is the shared Special Discard pile (see discard()).
    # - The chosen villain stays hidden in the Side pile until Whisper in the
    #   Dark or stage 2A brings it in.
    # - Passage counters are all-purpose markers, so that damage dealt to
    #   Shifting Corridors never eats them.
    # Origine : Merlin - scenario Shadow Labyrinth (Shadowland), 2026-12-18.
    elif vName == 'Shadow Labyrinth':
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        corridors = filter(lambda c: c.CardNumber == "65037", villainCards)
        if len(corridors) > 0:
            corridors[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        # Trap Deck card under Shifting Corridors: double-click it to reveal
        # the top card of the trap deck (see revealTrap, actions.py).
        # Origine : Merlin - deck Piege de Shadow Labyrinth (2026-12-18).
        table.create(trapDeckCardId, villainX(1, 0), tableLocations['villain'][1] + 92, 1, True)
        chosen = darkProtegeSetup(villainCards)
        if chosen is not None:
            chosen.moveTo(sideDeck())
        traps = filter(lambda c: "Trap!" in c.properties["Attribute"], encounterDeck())
        for c in traps:
            c.moveTo(specialDeck())
        specialDeck().shuffle()
        update()
        if len(corridors) > 0:
            perPlayer = 7 if getGlobalVariable("difficulty") == "1" else 10
            corridors[0].markers[AllPurposeMarker] = perPlayer * len(getPlayers())
        notify("Shadow Labyrinth: trap deck of {} cards in the Special pile, the chosen Dark Protege is set aside facedown (Side pile).".format(len(traps)))

    else:
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])

    update()
    shuffle(encounterDeck())
    villainSetup(vName)


def scenarioSetup_fm(group=table, x = 0, y = 0):
    # Global Variables
    gameDifficulty = getGlobalVariable("difficulty")
    vName = getGlobalVariable("villainSetup")

    # Move cards from Villain Deck to Encounter and Scheme Decks
    # A "leader" IS the villain of its scenario (Civil War, Synthezoid Smackdown):
    # its cards carry Type "leader", never "villain". The official scenarioSetup()
    # already filters on both (see the same line at the top of this file); the fanmade
    # one did not, so villainCards came out empty and the generic branch below raised
    # IndexError on villainCards[0] - in the player's face, with no villain on the table.
    # Origine : Merlin - premiers scenarios de leader fanmade (Boomguy), 2026.
    villainCards = sorted(filter(lambda card: (card.Type == "villain" or card.Type == "leader"), villainDeck()), key=lambda c: c.CardNumber)
    mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.CardNumber)
    villainEnvCards = sorted(filter(lambda card: card.Type == "environment", encounterDeck()))
    villainAttCards = sorted(filter(lambda card: card.Type == "attachment", encounterDeck()))

    if vName == 'Celestial Messiah (By CptScorp)':
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        deadlyVineCards = filter(lambda card: card.Name == "Deadly Vines", sideDeck())
        for i in range(0, len(getPlayers())):
            deadlyVineCards[i].moveToTable(playerX(i), 0)

    elif vName == 'Fin Fang Foom (By Nugget)':
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[2].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        villainCards[0].moveToTable(villainX(1, 0)+11, tableLocations['villain'][1]+23)
        villainCards[1].moveToTable(villainX(1, 0)+17, tableLocations['villain'][1]+53)
        villainCards[3].moveToTable(villainX(1, 0)+14, tableLocations['villain'][1]+73)

    elif vName == "Graviton (By XB)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard = filter(lambda card: card.Name == "Dark Matter", encounterDeck())
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])
        ssCard = filter(lambda card: card.Name == "Seismic Uprising", encounterDeck())
        ssCard[0].moveToTable(tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])

    elif vName == "Dragon's Madripoor (By Merlin)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        minionCards = filter(lambda card: card.Name == "Hand Soldier", encounterDeck())
        for i in range(0, len(getPlayers())):
            minionCards[i].moveToTable(playerX(i), 0)
 
    elif vName == "Killmonger (By JustATuna)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCards = filter(lambda card: card.Attribute == "Objective.", encounterDeck())
        for i in range(0, len(envCards)):
            envCards[i].moveToTable(-140 + 70 * i, -130)

    elif vName == "Minotaur (By Jammydude44)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard = filter(lambda card: card.Name == "Roxxon Energy", sideDeck())
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])
        showGroup(sideDeck(), True)
        update()
        ssCard = sideDeck().top()
        ssCard.moveToTable(tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])

    elif vName == "Laufey (By Jammydude44)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        thorCard = filter(lambda card: card.Name == "Thor", sideDeck())
        thorCard[0].moveToTable(villainX(1, 0), tableLocations['villain'][1]+100)
        envCard = filter(lambda card: card.Name == "King of the Frost Giants", sideDeck())
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])
        minionCards = filter(lambda card: card.Name == "Frost Giant Archer", encounterDeck())
        for i in range(0, len(getPlayers())):
            minionCards[i].moveToTable(playerX(i), 0)
        showGroup(sideDeck(), True)
        showGroup(sideDeckDiscard(), False)

    elif vName == "Malekith (By Jammydude44)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        ssCards = sorted(filter(lambda card: card.Type == "side_scheme", sideDeck()), key=lambda c: c.CardNumber)
        for idx, c in enumerate(ssCards):
            c.moveToTable(villainX(len(ssCards),idx)-15, tableLocations['villain'][1]+90)

    elif vName == "Mandarin (By Designhacker)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard = filter(lambda card: card.Name == "E.M.P. Disruption", sideDeck())
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])

    elif vName == "Mister Negative (By Andy)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        ssCard = filter(lambda card: card.Name == "Demons Unleashed", encounterDeck())
        ssCard[0].moveToTable(tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])

    elif vName == "Purple Man (By Designhacker)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard = filter(lambda card: card.Name == "Villains For Hire", sideDeck())
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])

    elif vName == "The Zodiac (By TopBanana)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        showGroup(sideDeck(), True)

    elif vName == "Vermin (by Nugget)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard = filter(lambda card: card.Name == "Even More Rats", encounterDeck())
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])
        # Regular Rats minion engaged with each player
        minionCard = filter(lambda card: card.CardNumber == "500107", encounterDeck())
        for i in range(0, len(getPlayers())):
            minionCard[i].moveToTable(playerX(i), 0)

    elif vName == "Scorpion (by Nugget)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        supCard = filter(lambda card: card.Name == "J. Jonah Jameson", encounterDeck())
        supCard[0].moveToTable(0, 0)
        attCard = filter(lambda card: card.Name == "Scorpion's Tail", encounterDeck())
        attCard[0].moveToTable(tableLocations['villain'][0]-15, tableLocations['villain'][1]+5)

    elif vName == "Lizard (by Nugget)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        # The Villain starts in Curtis Connors Side
        villainCards[0].alternate = 'b'
        # Put the Reptilian Rage environment into play.
        envCard = filter(lambda card: card.Name == "Reptilian Rage", encounterDeck())
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])

    elif vName == "Vulture (by Nugget)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard = filter(lambda card: card.Name == "S.H.I.E.L.D. Wingsuits", encounterDeck())
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])

    elif vName == "Skrull Empire (By Kajislav)":
        if gameDifficulty == "0":
            envCard = filter(lambda card: card.Name == "Skrull Empire I", removedFromGameDeck())
        else:
            envCard = filter(lambda card: card.Name == "Skrull Empire II", removedFromGameDeck())
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])
        shuffle(sideDeck())

    elif vName == "Super-Skrull (By Kajislav)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        shuffle(sideDeck())

    elif vName == "Paibok (By Kajislav)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        villainCards[0].markers[AllPurposeMarker] += 1

    elif vName == "Secret Invasion (By Kajislav)":
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        envCard = filter(lambda card: card.Name == "Who Do You Trust?", encounterDeck())
        envCard[0].moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])
        shuffle(sideDeck())
        sideDeck().visibility = "all"

    #------------------------------------------------------------
    # Leaders (Civil War), fan-made side
    #------------------------------------------------------------
    # Same setup as the six official leaders, whose blocks these follow exactly:
    # the side's main scheme, the leader, then the two cards the scenario asks
    # for - the leader's side scheme (right of the main scheme) and the
    # attachment its "Setup" text names (in the environment slot, from where the
    # player attaches it to the leader).
    # Main schemes are sorted by Stage, as on the official side: the side brings
    # two (1A then 2A) and only the first one is put out here.
    # Cards are looked up with revealFanmadeCardOnSetup(), which falls back on the
    # name when the number has changed: these four numbers were still the ones from
    # before both sets were merged into "civil_war_expansion_1_by_boomguy", and
    # neither Shieldmaiden nor Valhalla was put out (found in play, 2026-09-21).
    # Origine : Merlin - premiers leaders fanmade (Boomguy), 2026.
    elif vName == 'Valkyrie':
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealFanmadeCardOnSetup("Valhalla", "208723", "valkyrie_by_boomguy", tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])
        revealFanmadeCardOnSetup("Shieldmaiden", "208716a", "valkyrie_by_boomguy", tableLocations['environment'][0], tableLocations['environment'][1])

    elif vName == 'Quicksilver':
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        revealFanmadeCardOnSetup("Serval Industries", "208711", "quicksilver_by_boomguy", tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])
        revealFanmadeCardOnSetup("Friction Resistance", "208705", "quicksilver_by_boomguy", tableLocations['environment'][0], tableLocations['environment'][1])

    # The Big Apple (MC/DC 2026, The City Never Sleeps): a board layout, like the
    # Sinister Six. Main scheme 1A, Setup: "Place the 9 locations in numerical
    # order in a 3x3 grid. Place one chosen Capo villain next to each row. Create
    # the 9-card Leads deck. Reveal The City and Never Sleeps environments."
    # Recommended setup (campaign guide, p. 3): main scheme, The City and Never
    # Sleeps on a top row, the grid below, one Capo at the end of each row - each
    # row is that Capo's turf. Locations come from the Special pile and the eight
    # Capos from the Villain pile (mandatoryModular of the setup card); the order
    # of the CardNumbers is the geography of the grid (1 Hell's Kitchen ... 9
    # Chinatown). The host picks the three Capos (random if the dialog is
    # cancelled); side B in expert mode. The others stay in the Villain pile, set
    # aside. The grid is laid out as high as the board allows, to clear the
    # heroes row.
    # Optional Uptown Expansion (campaign guide, p. 2): "add the three new
    # locations at the top of the grid according to the instructions on main
    # scheme 1A. Shuffle the three LEAD cards from the expansion into the Leads
    # deck, and randomly select 4 CAPO villains for the game instead of 3." Its
    # set is a sub-deck of the scenario in the data (no setup card of its own, so
    # it can no longer be picked as one of the two modular sets): it is loaded
    # here only when the host asks for it. With the extra row the top row would
    # push the grid onto the heroes row, so the main scheme and the two
    # environments then move to a column on the left of the grid.
    # Origine : Merlin - scenario The Big Apple (The City Never Sleeps), 2026-10-11.
    elif vName == 'The Big Apple':
        # Steps of 70 x 94 for 63 x 88 cards: with 67 x 92 the locations touched
        # and looked overlapped in game (reported by Merlin). Four rows from
        # y = -250 end at y = 120, the heroes row.
        colW = 70
        rowH = 94
        gridX = -150
        topY = -250
        uptown = askChoice("The Big Apple: use the optional Uptown Expansion?", ["Yes", "No"]) == 1
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        if uptown:
            createCardsFromSet(specialDeck(), "uptown_expansion_by_mcdc", "Uptown", True)
            update()
            uptownCards = filter(lambda c: c.Owner == "uptown_expansion_by_mcdc", specialDeck())
            for c in filter(lambda c: c.Type == "obligation", uptownCards):
                c.moveTo(sideDeck())
            shuffle(sideDeck())
            for idx, c in enumerate(sorted(filter(lambda c: c.Type == "environment", uptownCards), key=lambda c: c.CardNumber)):
                c.moveToTable(gridX + idx * colW, topY)
            leftX = gridX - 100
            mainSchemeCards[0].moveToTable(leftX - 25, topY)
            revealFanmadeCardOnSetup("The City", "266005", "big_apple_scenario_campaign_1_by_mcdc", leftX, topY + rowH)
            revealFanmadeCardOnSetup("Never Sleeps", "266006", "big_apple_scenario_campaign_1_by_mcdc", leftX, topY + 2 * rowH)
            nbCapos = 4
        else:
            mainSchemeCards[0].moveToTable(gridX, topY)
            revealFanmadeCardOnSetup("The City", "266005", "big_apple_scenario_campaign_1_by_mcdc", gridX + 2 * colW, topY)
            revealFanmadeCardOnSetup("Never Sleeps", "266006", "big_apple_scenario_campaign_1_by_mcdc", gridX + 3 * colW, topY)
            nbCapos = 3
        # First row of the 3x3 grid: right under the top row, or under Uptown.
        gridY = topY + rowH
        locations = sorted(filter(lambda c: c.Owner == "locations_by_mcdc", specialDeck()), key=lambda c: c.CardNumber)
        for idx, c in enumerate(locations[:9]):
            c.moveToTable(gridX + (idx % 3) * colW, gridY + rowH * (idx / 3))
        capos = filter(lambda card: card.Type == "villain", villainDeck())
        chosen = []
        if not uptown:
            dlg = cardDlg(capos)
            dlg.min = 0
            dlg.max = 3
            dlg.title = "The Big Apple"
            dlg.text = "Choose the three Capo villains (cancel for a random pick):"
            chosen = dlg.show()
        if not chosen or len(chosen) != nbCapos:
            chosen = []
            pool = list(capos)
            while len(chosen) < nbCapos and len(pool) > 0:
                chosen.append(pool.pop(rnd(0, len(pool) - 1)))
        # One Capo per row of the board, top to bottom (Uptown row first).
        capoY = topY if uptown else gridY
        for row, c in enumerate(chosen):
            if gameDifficulty == "1":
                c.alternate = "b"
            c.moveToTable(gridX + 3 * colW, capoY + rowH * row)
        # One position token per player, on Midtown (The City: "Players mark their
        # location in the city with a token, starting in Midtown"). The token is a
        # single card with one face per seat (P1 to P4, Stat_Tokens set); each one
        # is handed to its player so that player can move it from location to
        # location. Tokens are fanned out on the card so all of them stay visible.
        # Origine : Merlin - scenario The Big Apple (The City Never Sleeps), 2026-10-11.
        midtown = filter(lambda c: c.CardNumber == "266032" or c.Name == "Midtown", table)
        if len(midtown) > 0:
            mX, mY = midtown[0].position
            seats = ["", "b", "c", "d"]
            for idx, p in enumerate(getPlayers()):
                token = table.create(positionTokenId, mX + 4 + (idx % 2) * 26, mY + 20 + (idx / 2) * 30, 1, True)
                if idx < len(seats):
                    token.alternate = seats[idx]
                if p != me:
                    token.controller = p
        notify("The Big Apple: players start in Midtown. Each player reveals a card from the Leads deck (Side pile).")

    # Punishment (MC/DC 2026, The City Never Sleeps): two villains on the table,
    # Punisher and the chosen Underling. Main scheme 1A, Setup: "Find Target Lock
    # and attach to Punisher, Focused side up. Find Justice or Punishment? and
    # reveal its setup side." That side: "Reveal the Underling villain (I for
    # standard, II for expert mode). Set their hit points to the numeral
    # (ignoring per_hero) in their printed hit point value. Attach In the
    # Crosshairs to them. Shuffle their encounter cards into the encounter deck,
    # following any Setup and When Revealed instructions. Flip this card."
    # The generic branch put villainCards[0] alone on the table - by CardNumber,
    # so sometimes the Underling instead of Punisher. Stages: createCardsFromSet()
    # already keeps only the right ones (Standard/Expert properties); the
    # Underling's first card is picked by initialUnderlingCard(), as in Fear No
    # Evil, and its own setup runs through underlingVillainSetup().
    # In the Crosshairs adds +5 per player: the Underling starts with its printed
    # number plus 5 per player. Set after update(), it also wins over the
    # automatic per-player value of autoCharges(), which only fills an empty one.
    # Origine : Merlin - scenario Punishment (The City Never Sleeps), 2026-10-11.
    elif vName == 'Punishment':
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        punisherCards = filter(lambda c: c.Owner == "punishment_scenario_campaign_3_by_mcdc", villainCards)
        underlingCards = filter(lambda c: c.Owner != "punishment_scenario_campaign_3_by_mcdc", villainCards)
        vilY = tableLocations['villain'][1]
        punX = villainX(2, 0)
        undX = villainX(2, 1)
        if len(punisherCards) > 0:
            punisherCards[0].moveToTable(punX, vilY)
            revealFanmadeCardOnSetup("Target Lock", "266085a", "punishment_scenario_campaign_3_by_mcdc", punX + 8, vilY + 20, True)
        justice = revealFanmadeCardOnSetup("Justice or Punishment?", "266084a", "punishment_scenario_campaign_3_by_mcdc", tableLocations['environment'][0], tableLocations['environment'][1])
        if len(underlingCards) > 0:
            underlingCard = initialUnderlingCard(underlingCards)
            underlingCard.moveToTable(undX, vilY)
            revealFanmadeCardOnSetup("In the Crosshairs", "266086", "punishment_scenario_campaign_3_by_mcdc", undX + 8, vilY + 20, True)
            update()
            printedHP = num(underlingCard.HP)
            underlingCard.markers[HealthMarker] = printedHP + 5 * len(getPlayers())
            underlingVillainSetup([underlingCard])
        if justice is not None:
            justice.alternate = 'b'
        notify("Punishment: Punisher is the active villain. The Underling's hit points are its printed number plus 5 per player (In the Crosshairs).")

    # Titannus (by Kajislav): a villain made of several pieces, in the spirit of
    # Fin Fang Foom above. Main scheme 1A, Setup: "Put the Titannus's Body
    # environment into play and attach each Body Part attachment to it, Intact
    # side faceup." The five Body Parts (Head, two Arms, two Legs) each take
    # damage and regeneration counters of their own (insert: Titannus's Body), so
    # none of them is stacked: they draw the giant's silhouette around the Body,
    # as on the scenario's board - Head on top; Arm, Body, Arm; the two Legs
    # below, half a card in. Laid out left of the villain, above the heroes row.
    # Intact is their default face.
    # Origine : Merlin - scenario Titannus (Kajislav), 2026-10-11.
    elif vName == 'Titannus':
        mainSchemeCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.Stage)
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])
        colW = 67
        rowH = 92
        bodyX = -260
        topY = -248
        revealFanmadeCardOnSetup("Titannus's Body", "209106", "titannus_by_kajislav", bodyX, topY + rowH)
        # CardNumber order: Head 209107a, Arms 209108a/209109a, Legs 209110a/209111a.
        slots = [(bodyX, topY),
                 (bodyX - colW, topY + rowH), (bodyX + colW, topY + rowH),
                 (bodyX - colW / 2, topY + 2 * rowH), (bodyX + colW / 2, topY + 2 * rowH)]
        bodyParts = sorted(filter(lambda c: c.Type == "attachment" and c.Owner == "titannus_by_kajislav" and "Body Part" in c.Attribute, encounterDeck()), key=lambda c: c.CardNumber)
        for idx, c in enumerate(bodyParts[:5]):
            c.moveToTable(slots[idx][0], slots[idx][1])

    else:
        # If we loaded the encounter deck - add the first villain and main scheme cards to the table
        mainSchemeCards[0].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
        villainCards[0].moveToTable(villainX(1, 0), tableLocations['villain'][1])

        # The Gardener (Guardians of The Flarking Galaxy): Groot Deck card under
        # the villain, double-click it to put the top card of the GROOT deck
        # (shared Special pile) into play, see revealGroot() in actions.py.
        # Origine : Merlin - deck GROOT de The Gardener (2026-12-20).
        if vName == 'The Gardener':
            table.create(grootDeckCardId, villainX(1, 0), tableLocations['villain'][1] + 92, 1, True)

        # Escape the Church (Guardians of The Flarking Galaxy), 1A: "Reveal
        # Church Homeworld." Put on the environment spot, left of the villain;
        # its "Setup." keyword alone would drop it under him (getSetupCards()).
        # Origine : Merlin - scenario Escape the Church (2026-12-20).
        if vName == 'Escape the Church':
            revealFanmadeCardOnSetup("Church Homeworld", "502141", "escape_the_church_by_justatuna", tableLocations['environment'][0], tableLocations['environment'][1])
            # Contents: "Raker (A). (Raker (B) instead for expert mode.)" His hit
            # points follow the face shown when he enters play (autoCharges()).
            if getGlobalVariable("difficulty") == "1":
                villainCards[0].alternate = 'b'

        # High Evolutionary (Guardians of The Flarking Galaxy), 1A, Setup:
        # "Place 1 progress counter here." All-purpose marker, kept when the
        # scheme is flipped to 1B, which counts them.
        # Origine : Merlin - scenario High Evolutionary (2026-12-20).
        if vName == 'High Evolutionary':
            update()
            mainSchemeCards[0].markers[AllPurposeMarker] = 1
            # Order in Entropy, side scheme of the recommended modular set: put
            # right of the main scheme; its "Setup." keyword alone would drop it
            # under the villain (getSetupCards()). Skipped when the set was not
            # chosen.
            # Origine : Merlin - scenario High Evolutionary (2026-12-20).
            if len(filter(lambda c: c.Name == "Order in Entropy" and c.Owner == "order_in_entropy_by_justatuna", encounterDeck())) > 0:
                revealFanmadeCardOnSetup("Order in Entropy", "502190", "order_in_entropy_by_justatuna", tableLocations['mainScheme'][0] + 100, tableLocations['mainScheme'][1])

    update()
    shuffle(encounterDeck())
    villainSetup(vName)


#------------------------------------------------------------
# Scheme setup
#------------------------------------------------------------
def nextSchemeStageSetup(vName = None):
    mute()
    schemeCards = []
    cw_Side = getGlobalVariable("CW_Side")

    """
    Reveal the next Scheme Stage at random else reveal the next scheme stage in numerical order.
    """
    if vName == None: return

    # Origine : Merlin - scenario The Gardener, vote de la 2B (2026-12-20).
    elif vName == 'The Gardener':
        gardenerNextScheme()
        return

    elif vName == 'Mansion Attack':
        msCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.CardNumber)
        if len(msCards) > 0:
            randomScheme = rnd(0, len(msCards)-1)
        for c in table:
            if c.Type == 'main_scheme':
                x, y = c.position
                c.moveTo(victoryDisplay())
                msCards[randomScheme].moveToTable(x, y)
                break

    elif vName == 'Mister Sinister':
        msCards = sorted(filter(lambda card: card.Type == "main_scheme" and card.Stage == "2", mainSchemeDeck()), key=lambda c: c.CardNumber)
        if len(msCards) > 0:
            randomScheme = rnd(0, len(msCards)-1)
        else:
            msCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.CardNumber)
            randomScheme = 0
        for c in table:
            if c.Type == 'main_scheme':
                x, y = c.position
                currentAcceleration = c.markers[AccelerationMarker]
                c.moveTo(removedFromGameDeck())
                msCards[randomScheme].moveToTable(x, y)
                msCards[randomScheme].markers[AccelerationMarker] = currentAcceleration

    else:
        for c in table:
            if c.Type == 'main_scheme' and len(mainSchemeDeck()) > 0:
                x, y = c.position
                currentScheme = num(c.CardNumber[:-1])
                currentAcceleration = c.markers[AccelerationMarker]
                c.moveToBottom(removedFromGameDeck())
                break

        for card in mainSchemeDeck():
            if num(card.CardNumber[:-1]) == currentScheme + 1 or cw_Side != '':
                card.moveToTable(x, y)
                card.anchor = False
                card.markers[AccelerationMarker] = currentAcceleration
                notify("{} advances scheme to '{}'".format(me, card))
                break

    """
    Specific 'When Revealed' instructions for the next scheme stage (official).
    """
    if vName == 'Klaw':
        for c in encounterDeck():
            if c.Type <> "minion":
                c.moveTo(encounterDiscardDeck())
                if len(encounterDeck()) == 0:
                    notifyBar("#FF0000", "No minion found. Discard pile has been shuffled back into encounter deck. Add 1 acceleration token!")
                    shuffleDiscardIntoDeck(encounterDiscardDeck())
                    break
            else:
                c.moveToTable(getFirstPlayerPosition()[0], getFirstPlayerPosition()[1]-100)
                notify("{} put into play with the first player".format(c.Name))
                break

    if vName == 'Morlock Siege':
        if card.CardNumber == "40078a": # Stage 2 main scheme
            # Hide treachery shuffled in encounter deck
            treacheryCard = filter(lambda card: card.CardNumber == "40080", sideDeck())
            treacheryCard[0].moveTo(encounterDeck())
            notifyBar("#FF0000", "Hide! treachery card has been shuffled into the encounter deck.")
            shuffle(encounterDeck())
            # Morlock Ally controlled by each player
            morlockCard = filter(lambda card: card.CardNumber == "40079", sideDeck())
            for i in range(0, len(getPlayers())):
                if len(getPlayers()) == 1:
                    morlockCard[i].moveToTable(playerX(i)-35, 0)
                    morlockCard[1].moveToTable(playerX(i)+35, 0)
                else:
                    morlockCard[i].moveToTable(playerX(i), 0)

    if vName == 'Baron Zemo':
        vCardOnTable = sorted(filter(lambda card: card.Type == "villain", table), reverse=True)
        vilX, vilY = vCardOnTable[0].position
        if card.CardNumber == "50168a": # Stage 2 main scheme
            shift = 0
            for c in shared.piles['Temporary']:
                c.moveToTable(vilX-70+shift, vilY+100)
                c.isFaceUp = False
                shift += 70

        if card.CardNumber == "50169a": # Stage 3 main scheme
            revealCardOnSetup("Baron Zemo's Sword", "50170", vilX-15, vilY+5, isAttachment=True)
            vCardOnTable[0].alternate = "b"
            clearMarker(vCardOnTable[0])
            setHPOnCharacter(vCardOnTable[0])

    """
    Specific 'When Revealed' instructions for the next scheme stage (fanmade).
    """
    # Endgame (Stage 2 of Kingpin's main scheme, 60162) is NOT flipped to its
    # "b" alternate here on purpose (2026-08-26, reverting an earlier
    # attempt) - the generic else branch above already finds and places this
    # entity correctly (60161 -> 60162, a normal "next entity" jump, no
    # difficulty trap here since Endgame is shared by both Kingpin
    # difficulties), on its default face 2A. Same convention as The King's
    # Gambit (see scenarioSetup() above, Art Museum Heist comment): the
    # player reveals it themselves via the normal Reveal action, which also
    # runs placeThreatOnScheme() for its "b" face (2B, Threat 7).
    # Origine : Merlin - voir la fiche de tracabilite pour le detail.
    if vName == 'Kingpin':
        # Endgame's own "When Revealed" (2A): "Each player finds their
        # nemesis minion... finds an Underling minion..." stays deliberately
        # non-automated, same reasoning as the nemesis mechanism in
        # scenarioSetup() above (title-match ambiguity). Its last sentence,
        # though, is unambiguous and mechanical: "In expert mode, the first
        # player finds and reveals the Organized Crime side scheme" - a
        # named-card reveal, same pattern already used elsewhere in this
        # file (Batroc's Alert Level, Thunderbolts' Justice Like Lightning).
        # Reported missing by Merlin after testing Expert mode.
        # Origine : Merlin - voir la fiche de tracabilite pour le detail.
        if card.CardNumber == "60162a" and getGlobalVariable("difficulty") == "1":
            revealCardOnSetup("Organized Crime", "60174", tableLocations['sideScheme'][0], tableLocations['sideScheme'][1])

    # Shadows in the Night: Fortress Lockdown (2A), "When Revealed: Change the
    # villain's position. Each player searches the encounter deck and discard
    # pile for a minion and reveals it. (Shuffle.)" The flip is mechanical;
    # each player picks their own minion.
    # Origine : Merlin - scenario Shadows in the Night (Shadowland), 2026-12-18.
    if vName == 'Shadows in the Night':
        if card.CardNumber == "65002a":
            changeVillainPosition()
            notify("Fortress Lockdown: each player searches the encounter deck and discard pile for a minion and reveals it, then shuffles.")

    # Shadow Labyrinth: Chamber of Vile Secrets (2A), "When Revealed: Do each
    # of the following: 1. Set Shifting Corridors aside. 2. Find the chosen
    # Dark Protege villain. Discard each status card, token, and attached card
    # from it. 3. Reveal the chosen villain's side A (side B instead in expert
    # mode)." The villain is either still set aside (Side pile) or in play as
    # Whisper in the Dark's minion. Attached cards are left to the players.
    # Printed hit points per player, and a tough status card for side B,
    # which has Toughness and enters play here (unlike a flip). If the chosen
    # villain was removed from the game earlier, nothing is revealed.
    # Origine : Merlin - scenario Shadow Labyrinth (Shadowland), 2026-12-18.
    if vName == 'Shadow Labyrinth':
        if card.CardNumber == "65039a":
            vX, vY = villainX(1, 0), tableLocations['villain'][1]
            for c in filter(lambda c: c.CardNumber == "65037", table):
                vX, vY = c.position
                c.moveTo(removedFromGameDeck())
            # The Trap Deck card goes with Shifting Corridors.
            # Origine : Merlin - deck Piege de Shadow Labyrinth (2026-12-18).
            for c in filter(lambda c: c.Type == "trap_deck", table):
                c.moveTo(removedFromGameDeck())
            protege = filter(lambda c: c.Owner == 'dark_protege' and c.Type == "villain", table)
            protege.extend(filter(lambda c: c.Owner == 'dark_protege' and c.Type == "villain", sideDeck()))
            if len(protege) == 0:
                notify("Chamber of Vile Secrets: the chosen Dark Protege is no longer in the game, nothing to reveal.")
            else:
                villain = protege[0]
                enters = villain.group != table
                if villain.group == table:
                    vX, vY = villain.position
                    for m in [HealthMarker, DamageMarker, ToughMarker, StunnedMarker, ConfusedMarker, AllPurposeMarker]:
                        villain.markers[m] = 0
                else:
                    villain.moveToTable(vX, vY)
                if getGlobalVariable("difficulty") == "1":
                    villain.alternate = "b"
                else:
                    villain.alternate = ""
                update()
                villain.markers[HealthMarker] = num(villain.properties["HP"]) * len(getPlayers())
                # A villain coming from the Side pile enters the table: the
                # OnCardsMoved automation (autoCharges) already gives side B its
                # tough status, read after this function sets the side, and the
                # marker is still 0 here, so calling it too gave 2 tough status
                # cards (seen in game, 2026-12-18). Only a villain already in
                # play (Whisper in the Dark) needs it from here.
                # Origine : Merlin - scenario Shadow Labyrinth (Shadowland), 2026-12-18.
                if not enters and villain.alternate == "b" and villain.markers[ToughMarker] == 0:
                    lookForToughness(villain)
                notify("Chamber of Vile Secrets: Shifting Corridors is set aside, {} is revealed. Discard any card attached to it.".format(villain.Name))

    if vName == "Vermin (by Nugget)":
        if card.CardNumber == "500105a": # Stage 2 main scheme
            revealCardOnSetup("Bringer of Plague", "500112", card.position[0] + 30, card.position[1] + 30)

    if vName == "Lizard (by Nugget)":
        if card.CardNumber == "500143a": # Stage 2 main scheme
            revealCardOnSetup("Reptile Research", "500157", card.position[0] + 30, card.position[1] + 30)
        if card.CardNumber == "500144a": # Stage 3 main scheme
            envCard = filter(lambda card: card.Name == "Reptilian Rage", table)
            clearMarker(envCard[0])
            addMarker(envCard[0], qty = 3)

    if vName == "Kraven (by Nugget)":
        if card.CardNumber == "500188a": # Stage 2 main scheme
            revealCardOnSetup("The Calypso Serum", "500195", card.position[0] + 30, card.position[1] + 30)


#------------------------------------------------------------
# Villain setup
#------------------------------------------------------------
def nextVillainStageSetup(vName = None):
    mute()
    gameDifficulty = getGlobalVariable("difficulty")
    """
    Reveal the next Villain Stage.
    """
    # Typhoid Mary (Fear No Evil) has no Stage B in Standard mode: Stage A
    # (60110) IS the whole Standard encounter, Stage B (60111, Bloody Mary's
    # tougher stats) is a separate entity reserved for Expert mode (see
    # initialUnderlingCard()), not a stage reached by advancing from A. This
    # check cannot live inside the vName dispatch below: vName here is the
    # SCENARIO (one of five Fear No Evil scenarios can lead to Typhoid Mary,
    # see underlingVillainSetup()), never 'typhoid_mary_by_ffg' itself. Left
    # unguarded, the generic branch further below would still find 60111 in
    # the villain deck (it legitimately exists there, for Expert games) and
    # wrongly swap in the Expert-strength Bloody Mary mid-game. Block it
    # here instead: defeating Standard Typhoid Mary/Bloody Mary wins the
    # encounter, there is nothing to advance to.
    # Origine : Merlin - voir la fiche de tracabilite pour le detail.
    vCardOnTable = filter(lambda card: card.Type == "villain", table)
    if len(vCardOnTable) > 0 and vCardOnTable[0].Owner == 'typhoid_mary_by_ffg' and vCardOnTable[0].CardNumber[:-1] == "60110" and gameDifficulty == "0":
        notify("{} : Typhoid Mary/Bloody Mary has no next stage in Standard mode, she is already defeated for good.".format(me))
        return

    if vName == None: return

    elif vName == 'The Wrecking Crew':
        villainOnTable = filter(lambda card: card.Type == 'villain', table)
        villainChoice = askChoice("Which villain is defeated ?", [c.Name for c in villainOnTable])
        vCards = filter(lambda card: card.Owner == villainOnTable[villainChoice-1].Owner and (card.Type == 'villain' or card.Type == 'side_scheme'), table)
        for c in vCards:
            c.moveToBottom(removedFromGameDeck())

    elif vName == 'Kang':
        vCardsOnTable = sorted(filter(lambda card: card.Type == "villain", table), key=lambda c: c.CardNumber)
        vCards = sorted(filter(lambda card: card.Type == "villain", villainDeck()), key=lambda c: c.CardNumber)
        msCardsOnTable = sorted(filter(lambda card: card.Type == "main_scheme", table), key=lambda c: c.CardNumber)
        msCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.CardNumber)
        update()
        if vCardsOnTable[0].CardNumber == "11001" or vCardsOnTable[0].CardNumber == "11034":# Kang I (Standard or Expert)
            y = vCardsOnTable[0].position[1]
            vCardsOnTable[0].moveToBottom(removedFromGameDeck())
            if msCardsOnTable[0].CardNumber == "11007b": # Stage 1 main scheme
                msX, msY = msCardsOnTable[0].position
                # Acceleration tokens stay with the main scheme when it
                # advances (same carry-over as the generic branch of
                # nextSchemeStageSetup() and the Mister Sinister branch).
                # This Kang-specific path swapped 1B for 2A (The Master of
                # Time) without it, so 1B's acceleration tokens were lost.
                # Origine : Merlin - legacy bug fix, Kang 1B -> 2A transition.
                currentAcceleration = msCardsOnTable[0].markers[AccelerationMarker]
                if len(getPlayers()) == 1:
                    msCards[0].moveToTable(msX, msY)
                else:
                    msCards[0].moveToTable(tableLocations['mainSchemeCentered'][0],tableLocations['mainSchemeCentered'][1])
                msCards[0].markers[AccelerationMarker] = currentAcceleration
                msCardsOnTable[0].moveToBottom(removedFromGameDeck())
                loop = len(vCards) - 1
                while loop > 0:
                    vCards = sorted(filter(lambda card: card.Type == "villain", villainDeck()), key=lambda c: c.CardNumber)
                    ssCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.CardNumber)
                    randomKang = rnd(0, len(vCards)-2)
                    if loop > len(getPlayers()):
                        vCards[randomKang].moveToBottom(removedFromGameDeck())
                        ssCards[randomKang].moveToBottom(removedFromGameDeck())
                    else:
                        vCards[randomKang].moveToTable(villainX(len(getPlayers()), len(getPlayers()) - loop), y)
                        ssCards[randomKang].moveToTable(villainX(len(getPlayers()), len(getPlayers()) - loop)-10, y+100)
                    loop -= 1
        else:
            choice = askChoice("Are all players ready to advance to stage 4A ?", ["Yes", "No"])
            if choice == None or choice == 2: return
            for c in vCardsOnTable:
                c.moveToBottom(removedFromGameDeck())
            # Same carry-over as the 1B -> 2A transition above: the
            # acceleration tokens must reach stage 4A (Kang's Wrath). By the
            # Forced Interrupt of 2B (The Master of Time) they all sit on 2B,
            # but the tokens of every main scheme in play are summed so that
            # one mistakenly left on a stage 3 scheme is not lost either.
            # Origine : Merlin - legacy bug fix, Kang stage 2/3 -> 4A transition.
            currentAcceleration = 0
            for c in msCardsOnTable:
                currentAcceleration += c.markers[AccelerationMarker]
                c.moveToBottom(removedFromGameDeck())
            vCards = sorted(filter(lambda card: card.Type == "villain", villainDeck()), key=lambda c: c.CardNumber)
            ssCards = sorted(filter(lambda card: card.Type == "main_scheme", mainSchemeDeck()), key=lambda c: c.CardNumber)
            lastIndex = len(vCards)-1
            vCards[lastIndex].moveToTable(villainX(1,0), tableLocations['villain'][1])
            ssCards[lastIndex].moveToTable(tableLocations['mainScheme'][0], tableLocations['mainScheme'][1])
            ssCards[lastIndex].markers[AccelerationMarker] = currentAcceleration

    elif vName == 'Tower Defense':
        for c in table:
            if c.Type == 'villain':
                if c.Name == 'Proxima Midnight':
                    x1, y1 = c.position
                    if len(c.alternates) > 1:
                        currentVillain1 = num(c.CardNumber[:-1])
                    else:
                        currentVillain1 = num(c.CardNumber)
                    currentStun1 = c.markers[StunnedMarker]
                    currentTough1 = c.markers[ToughMarker]
                    currentConfused1 = c.markers[ConfusedMarker]
                    currentAcceleration1 = c.markers[AccelerationMarker]
                    currentAllPurpose1 = c.markers[AllPurposeMarker]
                    c.moveToBottom(removedFromGameDeck())
                if c.Name == 'Corvus Glaive':
                    x2, y2 = c.position
                    if len(c.alternates) > 1:
                        currentVillain2 = num(c.CardNumber[:-1])
                    else:
                        currentVillain2 = num(c.CardNumber)
                    currentStun2 = c.markers[StunnedMarker]
                    currentTough2 = c.markers[ToughMarker]
                    currentConfused2 = c.markers[ConfusedMarker]
                    currentAcceleration2 = c.markers[AccelerationMarker]
                    currentAllPurpose2 = c.markers[AllPurposeMarker]
                    c.moveToBottom(removedFromGameDeck())

        for card in villainDeck():
            if len(card.alternates) > 1:
                checkNumber = num(card.CardNumber[:-1])
            else:
                checkNumber = num(card.CardNumber)
                if checkNumber == currentVillain1 + 1:
                    card.moveToTable(x1, y1)
                    card.markers[StunnedMarker] = currentStun1
                    card.markers[ToughMarker] = currentTough1
                    card.markers[ConfusedMarker] = currentConfused1
                    card.markers[AccelerationMarker] = currentAcceleration1
                    card.markers[AllPurposeMarker] = currentAllPurpose1
                    card.anchor = False
                if checkNumber == currentVillain2 + 1:
                    card.moveToTable(x2, y2)
                    card.markers[StunnedMarker] = currentStun2
                    card.markers[ToughMarker] = currentTough2
                    card.markers[ConfusedMarker] = currentConfused2
                    card.markers[AccelerationMarker] = currentAcceleration2
                    card.markers[AllPurposeMarker] = currentAllPurpose2
                    card.anchor = False
                    villainSetup(vName)
                    notify("{} advances Villain to the next stage".format(me))

    elif vName == 'Loki':
        vCards = sorted(filter(lambda card: card.Type == "villain", villainDeck()), key=lambda c: c.CardNumber)
        if len(vCards) > 0:
            randomLoki = rnd(0, len(vCards)-1) # Returns a random INTEGER value and use it to choose which Loki will be loaded

        for c in table:
            if c.Type == 'villain':
                x, y = c.position
                currentHealth = c.markers[HealthMarker]
                currentStun = c.markers[StunnedMarker]
                currentTough = c.markers[ToughMarker]
                currentConfused = c.markers[ConfusedMarker]
                currentAllPurpose = c.markers[AllPurposeMarker]
                choice = askChoice("What do you want to do ?", ["Put Loki in Victory Pile and bring another one", "Swap Loki with another Loki"])
                if choice == None: return
                if choice == 1:
                    c.moveTo(victoryDisplay())
                    vCards[randomLoki].moveToTable(x, y)
                    vCards[randomLoki].markers[ToughMarker] = currentTough
                    vCards[randomLoki].markers[StunnedMarker] = currentStun
                    vCards[randomLoki].markers[ConfusedMarker] = currentConfused
                    vCards[randomLoki].markers[AllPurposeMarker] = currentAllPurpose
                if choice == 2:
                    vCards[randomLoki].moveToTable(x, y)
                    vCards[randomLoki].markers[HealthMarker] = currentHealth
                    vCards[randomLoki].markers[ToughMarker] = currentTough
                    vCards[randomLoki].markers[StunnedMarker] = currentStun
                    vCards[randomLoki].markers[ConfusedMarker] = currentConfused
                    vCards[randomLoki].markers[AllPurposeMarker] = currentAllPurpose
                    c.moveTo(villainDeck())

    elif vName == 'Mansion Attack':
        vCards = sorted(filter(lambda card: card.Type == "villain", villainDeck()), key=lambda c: c.CardNumber)
        if len(vCards) > 0:
            randomVillain = rnd(0, len(vCards)-1) # Returns a random INTEGER value and use it to choose which Loki will be loaded
        for c in table:
            if c.Type == 'villain':
                x, y = c.position
                c.moveTo(victoryDisplay())
                vCards[randomVillain].moveToTable(x, y)
                if gameDifficulty == "1":
                    vCards[randomVillain].alternate = "b"

    elif vName == 'Morlock Siege':
        vCards = sorted(filter(lambda card: card.Type == "villain", villainDeck()), key=lambda c: c.CardNumber)
        if len(vCards) > 0:
            randomVillain = rnd(0, len(vCards)-1) # Returns a random INTEGER value and use it to choose which Loki will be loaded
        for c in table:
            if c.Type == 'villain':
                x, y = c.position
                c.moveTo(victoryDisplay())
                vCards[randomVillain].moveToTable(x, y)
                if gameDifficulty == "1":
                    vCards[randomVillain].alternate = "b"

    elif vName == 'Apocalypse':
        vCardOnTable = sorted(filter(lambda card: card.Type == "villain", table), key=lambda c: c.CardNumber)
        if vCardOnTable[0].CardNumber == "45101a":
            vCardOnTable[0].markers[HealthMarker] = 0
            vCardOnTable[0].alternate = "b"
            if vCardOnTable[0].markers[ToughMarker] == 0:
                lookForToughness(vCardOnTable[0])
            setHPOnCharacter(vCardOnTable[0])
        elif vCardOnTable[0].CardNumber == "45101b":
            x, y = vCardOnTable[0].position
            if len(vCardOnTable[0].alternates) > 1:
                currentVillain = num(vCardOnTable[0].CardNumber[:-1])
            else:
                currentVillain = num(vCardOnTable[0].CardNumber)
            currentStun = vCardOnTable[0].markers[StunnedMarker]
            currentTough = vCardOnTable[0].markers[ToughMarker]
            currentConfused = vCardOnTable[0].markers[ConfusedMarker]
            currentAcceleration = vCardOnTable[0].markers[AccelerationMarker]
            currentAllPurpose = vCardOnTable[0].markers[AllPurposeMarker]
            vCardOnTable[0].moveToBottom(removedFromGameDeck())

            vCards = sorted(filter(lambda card: card.Type == "villain", villainDeck()), key=lambda c: c.CardNumber)
            if len(vCards[0].alternates) > 1:
                checkNumber = num(vCards[0].CardNumber[:-1])
            else:
                checkNumber = num(vCards[0].CardNumber)
            if checkNumber == currentVillain + 1:
                vCards[0].moveToTable(x, y)
                vCards[0].markers[StunnedMarker] = currentStun
                vCards[0].markers[ToughMarker] = currentTough
                vCards[0].markers[ConfusedMarker] = currentConfused
                vCards[0].markers[AccelerationMarker] = currentAcceleration
                vCards[0].markers[AllPurposeMarker] = currentAllPurpose
                notify("{} advances Villain to the next stage".format(me))
        elif vCardOnTable[0].CardNumber == "45102a":
            vCardOnTable[0].markers[HealthMarker] = 0
            vCardOnTable[0].alternate = "b"
            if vCardOnTable[0].markers[ToughMarker] == 0:
                lookForToughness(vCardOnTable[0])
            setHPOnCharacter(vCardOnTable[0])

    elif vName == "Skrull Empire (By Kajislav)":
        if gameDifficulty == "0":
            envCard = filter(lambda card: card.Name == "Skrull Empire II", removedFromGameDeck())
        else:
            envCard = filter(lambda card: card.Name == "Skrull Empire III", removedFromGameDeck())
        if len(envCard) == 1:
            choice = askChoice("What do you want to do ?", ["Defeat current villain", "Defeat current Skrull Empire environment"])
        else:
            choice = 1
        if choice == None: return
        if choice == 1:
            selectedCard = filter(lambda card: card.Type == "villain" and card.hasProperty("Stage"), table)
            x, y = selectedCard[0].position
            currentVillain = num(selectedCard[0].CardNumber)
            notify("{} removed from table".format(selectedCard[0].Name))
            for c in villainDeck():
                checkNumber = num(c.CardNumber)
                if checkNumber == currentVillain + 3:
                    selectedCard[0].moveToBottom(removedFromGameDeck())
                    c.moveToTable(x, y)
                    notify("{} advances to the next Villain in sequential order".format(me))
     
        if choice == 2:
            selectedCard = filter(lambda card: card.Type == "villain" and not card.hasProperty("Stage"), table)
            x, y = selectedCard[0].position
            selectedCard[0].moveToBottom(removedFromGameDeck())
            for c in table:
                if isVillain([c]):
                    vilX, vilY = c.position
                    c.moveToBottom(removedFromGameDeck())
            if gameDifficulty == "0":
                envCard = filter(lambda card: card.Name == "Skrull Empire II", removedFromGameDeck())
            else:
                envCard = filter(lambda card: card.Name == "Skrull Empire III", removedFromGameDeck())
            envCard[0].moveToTable(x, y)
            for c in villainDeck():
                c.moveTo(removedFromGameDeck())
            for c in removedFromGameDeck():
                if isVillain([c]) and gameDifficulty == "0" and c.Stage == "II":
                    c.moveTo(villainDeck())
                elif isVillain([c]) and gameDifficulty == "1" and c.Stage == "III":
                    c.moveTo(villainDeck())
            vCards = sorted(filter(lambda card: card.Type == "villain", villainDeck()), key=lambda c: c.CardNumber)
            vCards[0].moveToTable(vilX, vilY)
            notify("{} advances Villain to the next stage".format(me))

    elif vName == 'Kingpin':
        # Kingpin (see scenarioSetup() above): its two internal stages are
        # the two alternate faces of the SAME entity (60159 or 60160), not
        # two separate entities - the generic else branch below would
        # wrongly look for the "next" CardNumber and pick up the OTHER
        # difficulty's entity (60159 -> 60160, i.e. "Standard defeated" ->
        # "Expert stage 1") instead of flipping Kingpin's own stage 1 to its
        # own stage 2. A plain alternate flip is enough: no marker to carry
        # over since it stays the same physical card, and neither the A2 nor
        # the B2 face has a "When Revealed" that needs setup code (checked
        # in set.xml).
        # Origine : Merlin - voir la fiche de tracabilite pour le detail.
        vCardOnTable = filter(lambda card: card.Type == "villain", table)
        if len(vCardOnTable) > 0:
            vCardOnTable[0].alternate = "b"
            notify("{} advances Villain to the next stage".format(me))

    # Shadows in the Night (Shadowland): the Dark Protege villain is ONE card,
    # side A then side B. Both main schemes read "Forced Interrupt: When the
    # villain would be defeated on side A, instead flip it to side B, reset its
    # hit points, and change the villain's position. Deal each player 1
    # facedown encounter card. If the villain is defeated on side B, the
    # players win the game." The generic branch below would look for another
    # villain card instead. Side B with Toughness gets its tough status card
    # (Merlin's call, 2026-12-18: the new side is treated like a new villain
    # stage, as Next Villain does elsewhere). Dealing the facedown cards is
    # left to the players (Ctrl+U on the encounter deck), as everywhere else.
    # Origine : Merlin - scenario Shadows in the Night (Shadowland), 2026-12-18.
    elif vName == 'Shadows in the Night':
        vCardOnTable = filter(lambda card: card.Type == "villain" and card.Owner == 'dark_protege', table)
        if len(vCardOnTable) == 0:
            return
        villain = vCardOnTable[0]
        if villain.alternate == "":
            villain.alternate = "b"
            villain.markers[HealthMarker] = darkProtegeHP(villain)
            update()
            if villain.markers[ToughMarker] == 0:
                lookForToughness(villain)
            notify("{} flips to side B, hit points reset.".format(villain.Name))
            changeVillainPosition()
            notify("Deal each player 1 facedown encounter card (Ctrl+U on the encounter deck).")
        else:
            notify("{} is defeated on side B: the players win the game!".format(villain.Name))

    # Shadow Labyrinth: no villain stage here. Whisper in the Dark brings the
    # chosen villain as a minion: "When Defeated: Set this minion aside." Once
    # Shifting Corridors is gone (stage 2A), defeating the villain wins the game.
    elif vName == 'Shadow Labyrinth':
        protege = filter(lambda card: card.Type == "villain" and card.Owner == 'dark_protege', table)
        corridors = filter(lambda card: card.CardNumber == "65037", table)
        if len(protege) > 0 and len(corridors) > 0:
            for m in [HealthMarker, DamageMarker, ToughMarker, StunnedMarker, ConfusedMarker, AllPurposeMarker]:
                protege[0].markers[m] = 0
            protege[0].alternate = ""
            notify("{} is defeated as a minion and set aside (Side pile).".format(protege[0].Name))
            protege[0].moveTo(sideDeck())
            for c in filter(lambda card: card.CardNumber == "65040", table):
                c.moveTo(specialDeckDiscard())
        elif len(protege) > 0:
            notify("{} is defeated: the players win the game!".format(protege[0].Name))
        else:
            whisper("Shifting Corridors cannot be defeated. Use \"Next Scheme\" when the last threat is removed from stage 1B.")

    else:
        for c in table:
            if isVillain([c]):
                x, y = c.position
                if len(c.alternates) > 1:
                    currentVillain = num(c.CardNumber[:-1])
                else:
                    currentVillain = num(c.CardNumber)
                currentStun = c.markers[StunnedMarker]
                currentTough = c.markers[ToughMarker]
                currentConfused = c.markers[ConfusedMarker]
                currentAcceleration = c.markers[AccelerationMarker]
                currentAllPurpose = c.markers[AllPurposeMarker]
                currentAlternate = c.alternate
                c.moveToBottom(removedFromGameDeck())

        for card in villainDeck():
            if len(card.alternates) > 1:
                checkNumber = num(card.CardNumber[:-1])
            else:
                checkNumber = num(card.CardNumber)
            if checkNumber == currentVillain + 1:
                card.moveToTable(x, y)
                card.markers[StunnedMarker] = currentStun
                card.markers[ToughMarker] = currentTough
                card.markers[ConfusedMarker] = currentConfused
                card.markers[AccelerationMarker] = currentAcceleration
                card.markers[AllPurposeMarker] = currentAllPurpose
                card.alternate = currentAlternate
                card.anchor = False
                # Fear No Evil Underlings need their OWN "When Revealed" text
                # re-run at every stage advance (Bullseye's Spine, Electro's
                # charge counters) - dispatched on the villain itself, not
                # vName (the scenario here), see underlingVillainSetup().
                # No-ops for anything it does not recognise, official
                # villains included - safe to call unconditionally.
                # Origine : Merlin - mise en place cablee en dur pour Fear No Evil (2026).
                underlingVillainSetup([card])
                villainSetup(vName)
                notify("{} advances Villain to the next stage".format(me))

    # Heart of Shadow (Shadowland): main scheme 1B, Dark Invitation, reads
    # "Forced Response: After Krahllak is defeated, advance this scheme to
    # stage 2A." The villain stage advance above is the defeat of Krahllak
    # (I in standard, II in expert); the scheme only follows while it is
    # still Dark Invitation - Beast Be Praised (2A/2B) is its last stage.
    # Origine : Merlin - scenario Heart of Shadow (Shadowland), 2026-12-18.
    if vName == 'Heart of Shadow':
        darkInvitation = filter(lambda c: c.Type == "main_scheme" and c.CardNumber[:5] == "65060", table)
        if len(darkInvitation) > 0:
            notify("Krahllak is defeated: Dark Invitation advances to stage 2A.")
            nextSchemeStageSetup(vName)


def creepingCorruptionSetup(ccCards):
    """Puts one Creeping Corruption into play under each player's control.

    Black Flower (Shadowland) holds 4 copies of Creeping Corruption, an
    encounter upgrade with the Setup keyword ("A card with setup begins the
    game in play", Shadowland rulebook p. 3; "Max 1 per player"). Heart of
    Shadow's main scheme 1A says it outright: "Each player puts a Creeping
    Corruption upgrade into play. Set the rest aside." The same applies when
    Black Flower is a modular set of another scenario, hence the dispatch on
    the card rather than on the scenario name. Setup side (A) faceup; each
    copy sits above its player's identity, the spare ones stay in the Side
    pile. Corruption counters are all-purpose markers.
    Origine : Merlin - Black Flower (Shadowland), 2026-12-18.
    """
    players = getPlayers()
    for idx, p in enumerate(players):
        if idx >= len(ccCards):
            break
        card = ccCards[idx]
        identity = filter(lambda c: c.controller == p and (c.Type == "hero" or c.Type == "alter_ego"), table)
        if len(identity) > 0:
            x, y = identity[0].position
            y = y - 95
        else:
            x, y = playerX(idx), tableLocations['hero'][1] - 95
        card.moveToTable(x, y)
        card.alternate = ""
        if p != me:
            # card.controller, not card.setController(): that method is gone from
            # OCTGN's script API 3.1.0.2 and raised an AttributeError with 2+ players.
            # Origine : Merlin - carte donnee a un autre joueur (2026-12-20).
            card.controller = p
    notify("Black Flower: each player puts a Creeping Corruption into play, the rest stays set aside (Side pile).")


def linkedTitles(card):
    """Titles named by a card's "Linked (A, B, or C)." keyword, as a list.

    Shadowland rulebook p. 2: a linked card is set aside, and only comes in
    when the card it names is used. Empty list for any other card.
    Origine : Merlin - Dark Protege (Shadowland), 2026-12-18.
    """
    found = re.search(r'Linked \(([^)]*)\)', card.properties["Text"])
    if not found:
        return []
    titles = re.split(r',\s*or\s+|,\s*|\s+or\s+', found.group(1))
    return [t.strip() for t in titles if t.strip()]

def darkProtegeSetup(villainCards):
    """Draws the Dark Protege villain of a Shadowland scenario.

    Main scheme 1A (Shadows in the Night): "Set the Dark Protege encounter
    set aside. Choose 1 random villain from that set and reveal its side A,
    then shuffle each card linked to that villain into the encounter deck."
    The six villains come in the Villain pile, their 10 linked cards in the
    encounter deck (each names three villains, 5 per villain). Keeps the
    chosen villain's linked cards there and removes the other
    linked cards from the game. Returns the chosen villain card, still in
    the Villain pile: the caller decides where it goes. The five others stay
    in that pile: loadVillain() reads it to know that a scenario is loaded.
    Origine : Merlin - Dark Protege (Shadowland), 2026-12-18.
    """
    protegeCards = filter(lambda c: c.Owner == 'dark_protege', villainCards)
    if len(protegeCards) == 0:
        notify("Dark Protege villains not found in the Villain pile!")
        return None
    chosen = protegeCards[rnd(0, len(protegeCards) - 1)]
    for c in filter(lambda c: c.Owner == 'dark_protege', encounterDeck()):
        titles = linkedTitles(c)
        if len(titles) > 0 and chosen.Name not in titles:
            c.moveTo(removedFromGameDeck())
    return chosen

def villainPositionCard():
    """The environment with the Villain Position trait (Shadows in the Night).

    Origine : Merlin - scenario Shadows in the Night (Shadowland), 2026-12-18.
    """
    found = filter(lambda c: c.CardNumber[:5] == "65003", table)
    if len(found) > 0:
        return found[0]
    return None

def changeVillainPosition():
    """ "Change the villain's position": flips the Villain Position card
    (rulebook p. 8), The Streets Below <-> Atop the Tenshu.
    Origine : Merlin - scenario Shadows in the Night (Shadowland), 2026-12-18.
    """
    card = villainPositionCard()
    if card is None:
        return
    if card.alternate == "":
        card.alternate = "b"
    else:
        card.alternate = ""
    notify("The villain's position changes: {}.".format(card.Name))

def darkProtegeHP(card):
    """Hit points of a Dark Protege villain on its current side.

    Printed value per player, plus 3 per player in expert mode: both main
    schemes of Shadows in the Night read "In expert mode, the villain gets
    (...) +3[per_hero] hit points."
    Origine : Merlin - scenario Shadows in the Night (Shadowland), 2026-12-18.
    """
    players = len(getPlayers())
    hp = num(card.properties["HP"]) * players
    if getGlobalVariable("difficulty") == "1":
        hp += 3 * players
    return hp


def initialUnderlingCard(villainCards):
    """
    Fear No Evil (fanmade) - which of the chosen Underling's own villain
    cards to place on the table at INITIAL setup, before
    underlingVillainSetup() runs. Bullseye, Electro, Hammerhead and Purple
    Man already start on the right stage for the chosen difficulty because
    their stage cards carry a Standard/Expert property in set.xml -
    createCardsFromSet() excludes Stage I from the villain deck entirely in
    Expert mode, so villainCards[0] (sorted by CardNumber) is already Stage
    II there, no code needed.
    Typhoid Mary's two stages (60110=Stage A, 60111=Stage B) carry NO such
    property (checked in set.xml, unlike the other four) - both stay in the
    deck regardless of difficulty, so villainCards[0] always resolves to
    Stage A. Expert mode is meant to start directly on Stage B (reported by
    Merlin after testing in Expert and getting Stage A) - checked explicitly
    here since the data does not filter it for us.
    Origine : Merlin - voir la fiche de tracabilite pour le detail.
    """
    if villainCards[0].Owner == 'typhoid_mary_by_ffg' and getGlobalVariable("difficulty") == "1":
        expertCard = filter(lambda card: card.CardNumber == "60111a", villainCards)
        if len(expertCard) > 0:
            return expertCard[0]
    return villainCards[0]


def underlingVillainSetup(villainCards):
    """
    Fear No Evil (fanmade) - own "When Revealed" setup instructions of the
    Underling villains (Bullseye, Electro, Hammerhead, Purple Man, Typhoid Mary).
    Dispatched on the villain's own Owner, NOT villainSetup()'s vName: vName stays
    bound to the SCENARIO there (needed for team-villain scenarios like The
    Wrecking Crew, where villainCards[0] is only the first of several villains),
    but Fear No Evil decouples scenario and villain (see nbUnderling in
    loadVillain.py) - the same Bullseye can be fought from any of five scenarios,
    so the dispatch key here has to be the villain itself.
    Called from two places: once at INITIAL setup, right after the villain is
    placed on the table, from each of the five scenario blocks in
    scenarioSetup() that can face an Underling ; and again on every later
    STAGE ADVANCE, from nextVillainStageSetup()'s generic branch, right after
    the new stage card is placed - unlike villainSetup(), which
    nextVillainStageSetup() still calls scenario-keyed (vName) for the
    team-villain scenarios that need it, this function is safe to call
    unconditionally there: it silently does nothing for any Owner it does not
    recognise, official villains included.
    Hammerhead and Purple Man have no setup instruction on any of their
    villain cards and are not listed here - checked for every stage, not just
    the first.
    Typhoid Mary and Kingpin are deliberately left as documented in the fiche
    de tracabilite, to be treated separately.
    Origine : Merlin - mise en place cablee en dur pour Fear No Evil (2026).
    """
    owner = villainCards[0].Owner

    if owner == 'bullseye_by_ffg':
        if villainCards[0].CardNumber == "60065": # Stage I
            # "When Revealed: Set aside Adamantium-Laced Spine (68A)." - moved to
            # the shared Temporary pile so it cannot be drawn as a random
            # Encounter card before Stage II explicitly finds it.
            spineCard = filter(lambda card: card.CardNumber == "60068a", encounterDeck())
            if len(spineCard) > 0:
                spineCard[0].moveTo(shared.piles['Temporary'])

        elif villainCards[0].CardNumber == "60066": # Stage II
            # "When Revealed: Find Adamantium-Laced Spine and attach it to
            # Bullseye." Two places to look, not one: in standard mode Stage I
            # ran first and set it aside in the Temporary pile ; in expert
            # mode Stage I is excluded from the deck entirely (Standard=True /
            # Expert=False on its card, checked in set.xml) and Stage II is
            # the very first villain card placed, so the Spine never left the
            # Encounter deck - Stage I's "set aside" never ran to begin with.
            # Origine : Merlin - jeu en expert demarre au palier II (2026).
            spineCard = filter(lambda card: card.CardNumber == "60068a", shared.piles['Temporary'])
            if len(spineCard) == 0:
                spineCard = filter(lambda card: card.CardNumber == "60068a", encounterDeck())
            if len(spineCard) > 0:
                spineCard[0].moveToTable(villainCards[0].position[0] - 35, villainCards[0].position[1] + 5)
                spineCard[0].sendToBack()

        elif villainCards[0].CardNumber == "60067": # Stage III
            # "When Revealed: Find Deranged Bloodlust and reveal it." - a side
            # scheme (60073), placed next to the villain like Klaw's Defense
            # Network (villainSetup()) since Fear No Evil scenarios have no
            # single shared main scheme position to anchor on (Protection
            # Racket has one main scheme per player, not one to offset from).
            revealCardOnSetup("Deranged Bloodlust", "60073", villainCards[0].position[0] + 100, villainCards[0].position[1] + 100)

    elif owner == 'electro_by_ffg':
        if villainCards[0].CardNumber == "60076": # Stage I
            # "When Revealed: Find Electric Charge, attach it to Electro, and
            # place 2 per hero charge counters on it." AllPurposeMarker directly,
            # not addMarker(): Electric Charge is an attachment, addMarker() would
            # still route it there today, but direct assignment keeps this
            # explicit rather than relying on addMarker()'s type-dispatch chain.
            chargeCard = revealCardOnSetup("Electric Charge", "60079", villainX(1, 0) - 35, tableLocations['villain'][1] + 5, isAttachment=True)
            chargeCard.markers[AllPurposeMarker] += 2 * len(getPlayers())

        elif villainCards[0].CardNumber == "60077": # Stage II - same text as Stage I
            # Electric Charge is already attached from Stage I by the time this
            # can be reached in normal play (villain stages only ever advance
            # forward) - "find and attach" has nothing left to do, only the
            # counters still apply.
            chargeCard = filter(lambda card: card.CardNumber == "60079", table)
            if len(chargeCard) > 0:
                chargeCard[0].markers[AllPurposeMarker] += 2 * len(getPlayers())
            else:
                chargeCard = revealCardOnSetup("Electric Charge", "60079", villainCards[0].position[0] - 35, villainCards[0].position[1] + 5, isAttachment=True)
                chargeCard.markers[AllPurposeMarker] += 2 * len(getPlayers())

        elif villainCards[0].CardNumber == "60078": # Stage III
            # "When Revealed: Place 3 charge counters on Electric Charge." - no
            # find/attach text this time, only the counters.
            chargeCard = filter(lambda card: card.CardNumber == "60079", table)
            if len(chargeCard) > 0:
                chargeCard[0].markers[AllPurposeMarker] += 3

    elif owner == 'typhoid_mary_by_ffg':
        # Typhoid Mary has stages "A"/"B" (CardNumber 60110*/60111*), not "I"/"II"/
        # "III" like the other four Underlings - checked in set.xml, not assumed.
        # villainCards[0] is whichever stage is on the table - Stage A in
        # Standard, Stage B directly in Expert since 2026-08-26 (see
        # initialUnderlingCard(), called before this from every scenario
        # block) - no stage count is hardcoded below either way.
        # Disturbed Psyche (60112) : "Setup: Put the villain into play on a random
        # side (and reveal it)." The environment card itself enters play through
        # the generic "Setup." keyword scan (getSetupCards(), called right after
        # scenarioSetup() in loadVillain.py) ; only the random starting side
        # (Typhoid Mary / Bloody Mary persona, same card, alternate "a"/"b" - NOT
        # the stage letter) is specific to the villain and cabled here. Neither
        # Stage A face has a "When Revealed" of its own (checked in set.xml: only
        # a Forced Interrupt on both, never automated in this engine) - nothing
        # else to do at this point.
        # Fix: the default (Typhoid Mary) face has no declared alternate
        # named "a" in set.xml - only "b" (Bloody Mary) is a real alternate,
        # so the default face is reset like everywhere else in this engine,
        # with an empty string, not the literal "a".
        # Origine : Merlin - voir la fiche de tracabilite pour le detail.
        villainCards[0].alternate = "" if rnd(0, 1) == 0 else "b"


def villainSetup(vName = ''):
    # Global Variables
    gameDifficulty = getGlobalVariable("difficulty")

    vCardOnTable = sorted(filter(lambda card: (card.Type == "villain" or card.Type == "leader"), table), reverse=True)
    msCardOnTable = sorted(filter(lambda card: card.Type == "main_scheme", table))
    villainEnvCards = sorted(filter(lambda card: card.Type == "environment", encounterDeck()))
    villainAttCards = sorted(filter(lambda card: card.Type == "attachment", encounterDeck()))
    vilX, vilY = vCardOnTable[0].position
    msX, msY = msCardOnTable[0].position
    ssX = msX + 100
    ssY = msY

    # Black Flower (Shadowland), in any scenario: one Creeping Corruption per
    # player begins the game in play (Setup keyword). The four copies load
    # straight into the Side pile (DefaultSetupPile, like Enchantress's
    # Hypnotic Gaze charms), never into the encounter deck. Done once: later
    # calls (one per villain stage advance) find a copy already in play.
    # Origine : Merlin - Black Flower (Shadowland), 2026-12-18.
    ccCards = filter(lambda card: card.CardNumber[:5] == "65072", sideDeck())
    ccInPlay = filter(lambda card: card.CardNumber[:5] == "65072", table)
    if len(ccCards) > 0 and len(ccInPlay) == 0:
        creepingCorruptionSetup(ccCards)

    """
    Specific instructions for the villain (official).
    """
    if vName == 'Rhino':
        if vCardOnTable[0].CardNumber == "01095": # Rhino II
            revealCardOnSetup("Breakin' & Takin'", "01107", ssX, ssY)


    if vName == 'Klaw':
        if msCardOnTable[0].CardNumber == "01116a": # Stage 1 main scheme
            revealCardOnSetup("Defense Network", "01125", ssX, ssY)

        if vCardOnTable[0].CardNumber == "01114": # Klaw II
            ssCard1_OnTable = filter(lambda card: card.CardNumber == "01125", table)
            # Check if Defense Network already on table to adapt card's position for 2nd side scheme
            if len(ssCard1_OnTable) > 0:
                ssX = ssCard1_OnTable[0].position[0] + 100
                ssY = ssCard1_OnTable[0].position[1]
            revealCardOnSetup("'Immortal' Klaw", "01127", ssX, ssY)
            if vCardOnTable[0].markers[HealthMarker] == 0:
                setHPOnCharacter(vCardOnTable[0])
            addMarker(vCardOnTable[0], 0, 0, qty = 10)


    if vName == 'Ultron':
        if msCardOnTable[0].CardNumber == "01137a": # Stage 1 main scheme
            revealCardOnSetup("Ultron Drones", "01140", tableLocations['environment'][0], tableLocations['environment'][1])
        if vCardOnTable[0].CardNumber == "01136": # Ultron III
            revealCardOnSetup("Ultron's Imperative'", "01150", ssX, ssY)


    if vName == 'Green Goblin: Risky Business':
        if msCardOnTable[0].CardNumber == "02004a": # Stage 1 main scheme
            c = revealCardOnSetup("Criminal Enterprise", "02006a", tableLocations['environment'][0], tableLocations['environment'][1])
            addMarker(c, 0, 0, qty = 2 * len(getPlayers()))


    if vName == 'Green Goblin: Mutagen Formula':
        if msCardOnTable[0].CardNumber == "02017a": # Stage 1 main scheme
            minionCard = filter(lambda card: card.CardNumber == "02024", encounterDeck()) # Goblin Thrall minion
            for i in range(0, len(getPlayers())):
                minionCard[i].moveToTable(playerX(i), 0)


    if vName == 'Absorbing Man':
        if msCardOnTable[0].CardNumber == "04079a": # Stage 1 main scheme
            # "None Shall Pass" asks for an environment before the first turn:
            # "Discard cards from the encounter deck until an environment is
            # discarded. Put that card into play and shuffle the encounter
            # discard pile into the encounter deck."
            # Nothing did it, so the scenario started with no environment at all
            # and an encounter deck still in its dealt order.
            # The cards are really discarded one by one from the top, as the
            # card says: taking the first environment straight out of the deck
            # would leave the cards above it in place, and the shuffle that ends
            # the instruction exists precisely to undo that peek.
            # Origine : Merlin - regle de la manigance principale 04079a.
            envCard = None
            while len(encounterDeck()) > 0:
                topCard = encounterDeck()[0]
                topCard.moveTo(encounterDiscardDeck())
                if topCard.Type == "environment":
                    envCard = topCard
                    break
            if envCard is not None:
                envCard.moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])
                notify("{} enters play as the environment.".format(envCard.Name))
            else:
                notify("No environment found in the encounter deck.")
            for c in encounterDiscardDeck():
                c.moveTo(encounterDeck())
            update()
            shuffle(encounterDeck())

        if vCardOnTable[0].CardNumber == "04077": # Absorbing Man II
            revealCardOnSetup("Super Absorbing Power", "04092", ssX, ssY)


    if vName == 'Crossbones':
        if vCardOnTable[0].CardNumber == "04059": # Crossbones II
            revealCardOnSetup("Crossbones' Machine Gun", "04064", vilX-35, vilY+5, isAttachment=True)


    if vName == 'Taskmaster':
        if msCardOnTable[0].CardNumber == "04096a": # Stage 1 main scheme
            revealCardOnSetup("Hydra Patrol", "04154", ssX, ssY)


    if vName == 'Zola':
        if msCardOnTable[0].CardNumber == "04112a": # Stage 1 main scheme
            revealCardOnSetup("Hydra Prison", "04122", ssX, ssY)

            # Ultimate Bio-Servant minion engaged with each player
            minionCard = filter(lambda card: card.CardNumber == "04114", encounterDeck())
            for i in range(0, len(getPlayers())):
                minionCard[i].moveToTable(playerX(i), 0)

        if vCardOnTable[0].CardNumber == "04110": # Zola II
            ssCard1_OnTable = filter(lambda card: card.CardNumber == "04122", table)
            # Check if Hydra Prison already on table to adapt card's position for 2nd side scheme
            if len(ssCard1_OnTable) > 0:
                ssX = ssCard1_OnTable[0].position[0] + 100
                ssY = ssCard1_OnTable[0].position[1]
            revealCardOnSetup("Test Subjects", "04123", ssX, ssY)


    if vName == 'Red Skull':
        ssCard = filter(lambda card: card.CardNumber == "04139", sideDeck()) # The Red House side scheme
        if msCardOnTable[0].CardNumber == "04128a" and len(ssCard) > 0: # Stage 1 main scheme
            ssCard[0].moveToTable(ssX, ssY)


    if vName == 'Drang':
        if msCardOnTable[0].CardNumber == "16061a": # Stage 1 main scheme
            revealCardOnSetup("Badoon Ship", "16063", tableLocations['environment'][0], tableLocations['environment'][1])
            revealCardOnSetup("Milano", "16142", playerX(0), 0) # Give Milano to 1st player

        if vCardOnTable[0].CardNumber == "16059": # Drang II
            revealCardOnSetup("Drang's Spear", "16064", vilX-20, vilY+5, isAttachment=True)


    if vName == 'Collector 2':
        if msCardOnTable[0].CardNumber == "16082a": # Stage 1 main scheme
            revealCardOnSetup("Library Labyrinth", "16085a", tableLocations['environment'][0], tableLocations['environment'][1])


    if vName == 'Nebula':
        if msCardOnTable[0].CardNumber == "16091a": # Stage 1 main scheme
            revealCardOnSetup("Nebula's Ship", "16093", tableLocations['environment'][0], tableLocations['environment'][1])
            revealCardOnSetup("Milano", "16142", playerX(0), 0) # Give Milano to 1st player
            revealCardOnSetup("Power Stone", "16149", vilX-20, vilY+10, isAttachment=True)


    if vName == 'Ronan':
        if msCardOnTable[0].CardNumber == "16106a": # Stage 1 main scheme
            revealCardOnSetup("Kree Command Ship", "16108", tableLocations['environment'][0] - 20, tableLocations['environment'][1])
            revealCardOnSetup("Milano", "16142", playerX(0), 0) # Give Milano to 1st player
            revealCardOnSetup("Universal Weapon", "16109", vilX-25, vilY+5, isAttachment=True)
            revealCardOnSetup("Power Stone", "16149", playerX(0) - 20, tableLocations['hero'][1]+5, isAttachment=True) # Attach Power Stone to 1st player

        if vCardOnTable[0].CardNumber == "16104": # Ronan II
            revealCardOnSetup("Cut the Power", "16111", ssX, ssY)

        if vCardOnTable[0].CardNumber == "16105": # Ronan III
            ssCard1_OnTable = filter(lambda card: card.CardNumber == "16111", table)
            # Check if 'Cut the Power' already on table to adapt card's position for 2nd side scheme
            if len(ssCard1_OnTable) > 0:
                ssX = ssCard1_OnTable[0].position[0] + 100
                ssY = ssCard1_OnTable[0].position[1]
            revealCardOnSetup("Superior Tactics", "16113", ssX, ssY)


    if vName == 'Tower Defense':
        if msCardOnTable[0].CardNumber == "21098a" or msCardOnTable[1].CardNumber == "21099a": # Stage 1 main scheme
            minionCard = filter(lambda card: card.CardNumber == "21102", encounterDeck()) # Black Order Besieger
            for i in range(0, len(getPlayers())):
                minionCard[i].moveToTable(playerX(i), 0)


    if vName == 'Thanos':
        if msCardOnTable[0].CardNumber == "21114a": # Stage 1 main scheme
            infinityCard = sorted(filter(lambda card: card.CardNumber == "21129", specialDeck())) # Infinity Gauntlet attachment
            infinityCard[0].moveToTable(tableLocations['environment'][0]-20, tableLocations['environment'][1])
            revealCardOnSetup("Sanctuary", "21116", ssX, ssY)

        if vCardOnTable[0].CardNumber == "21112": # Thanos II
            revealCardOnSetup("Thanos's Helmet", "21118", vilX-15, vilY+5, isAttachment=True)

        if vCardOnTable[0].CardNumber == "21113": # Thanos III
            revealCardOnSetup("Thanos's Armor", "21117", vilX-30, vilY+10, isAttachment=True)


    if vName == 'Hela':
        if msCardOnTable[0].CardNumber == "21138a": # Stage 1 main scheme
            odinCard = filter(lambda card: card.CardNumber == "21139a", sideDeck()) # Odin ally captive side
            odinCard[0].moveToTable(msX - 15, msY - 15)
            odinCard[0].sendToBack()
            ssCard = filter(lambda card: card.CardNumber == "21140", sideDeck()) # Gnipahellir side scheme
            ssCard[0].moveToTable(ssX, ssY)
            garmCard = filter(lambda card: card.CardNumber == "21143", sideDeck()) # Garm (minion)
            garmCard[0].moveToTable(playerX(0), 0) # Engage with 1st player


    if vName == 'Loki':
        if msCardOnTable[0].CardNumber == "21165a": # Stage 1 main scheme
            infinityCard = sorted(filter(lambda card: card.CardNumber == "21129", specialDeck())) # Infinity Gauntlet attachment
            infinityCard[0].moveToTable(tableLocations['environment'][0]-20, tableLocations['environment'][1])
            revealCardOnSetup("War in Asgard", "21167", ssX, ssY)


    if vName == 'Sandman':
        if msCardOnTable[0].CardNumber == "27064a": # Stage 1 main scheme
            c = revealCardOnSetup("City Streets", "27065", tableLocations['environment'][0], tableLocations['environment'][1])
            addMarker(c, 0, 0, 4)


    if vName == 'Venom':
        if msCardOnTable[0].CardNumber == "27076a": # Stage 1 main scheme
            revealCardOnSetup("Bell Tower", "27077a", tableLocations['environment'][0], tableLocations['environment'][1])

        if vCardOnTable[0].CardNumber == "27074": # Venom II
            revealCardOnSetup("Tooth and Nail", "27081", ssX, ssY)


    if vName == 'Mysterio':
        if msCardOnTable[0].CardNumber == "27087a": # Stage 1 main scheme
            minionCard = filter(lambda card: card.CardNumber == "27091", encounterDeck()) # Shifting Apparition minion
            for i in range(0, len(getPlayers())):
                minionCard[i].moveToTable(playerX(i), 0)

            if vCardOnTable[0].CardNumber == "27085": # Mysterio II
                for p in getPlayers():
                    first_encounter_card = encounterDeck()[0]
                    first_encounter_card.moveTo(p.Deck)

                    # If players have been loaded before Villain: reset their hand and draw again
                    if len(p.piles['Hand']) > 0:
                        notify("{} cards already in {}'s hand - Shuffle back into deck and draw a new hand (Mysterio II setup)".format(len(p.piles['Hand']), me.name))
                        for c in p.piles['Hand']:
                            c.moveTo(p.Deck)
                            shuffle(p.Deck)
                        drawMany(p.deck, maxHandSize(p), True)
                notifyBar("#0000FF", "Mysterio II: first encounter card has been shuffled into players deck!")


    if vName == 'Sinister Six':
        if msCardOnTable[0].CardNumber == "27100a": # Stage 1 main scheme
            revealCardOnSetup("Light at the End", "27102a", tableLocations['mainSchemeCentered'][0]+100, tableLocations['villain'][1]+100)


    if vName == 'Venom Goblin':
        if msCardOnTable[0].CardNumber == "27116a": # Stage 1 main scheme
            msCards = filter(lambda card: card.Type == "main_scheme", mainSchemeDeck())
            for idx, c in enumerate(msCards):
                c.moveToTable(villainX(3, idx), tableLocations['villain'][1]+100)


    if vName == 'Sabretooth':
        if msCardOnTable[0].CardNumber == "32063a": # Stage 1 main scheme
            revealCardOnSetup("Robert Kelly", "32066", ssX, ssY)
            revealCardOnSetup("Find the Senator", "32065a", ssX, ssY)


    if vName == 'Project Wideawake':
        if msCardOnTable[0].CardNumber == "32087a": # Stage 1 main scheme
            revealCardOnSetup("Operation Zero Tolerance", "32104", ssX, ssY)
            revealCardOnSetup("Mutants at the Mall", "32088a", ssX+100, ssY)


    if vName == 'Master Mold':
        if msCardOnTable[0].CardNumber == "32112a": # Stage 1 main scheme
            magnetoAlly = table.create("47d34c5d-5319-45a9-a2d6-1fb975032172", 0, 0, 1, True)
            magnetoAlly.alternate = "b"


    if vName == 'Mansion Attack':
        if msCardOnTable[0].CardNumber == "32125a": # Stage 1 main scheme
            revealCardOnSetup("Save The School", "32130", tableLocations['environment'][0], tableLocations['environment'][1])


    if vName == 'Magneto':
        if msCardOnTable[0].CardNumber == "32141a": # Stage 1 main scheme
            revealCardOnSetup("Operation Zero Tolerance", "32144a", ssX, ssY)


    if vName == 'MaGog':
        if msCardOnTable[0].CardNumber == "39002a": # Stage 1 main scheme
            revealCardOnSetup("The Champion (Booing Crowd)", "39003a", tableLocations['environment'][0] - 70, tableLocations['environment'][1])
            revealCardOnSetup("The Challengers (Booing Crowd)", "39004a", tableLocations['environment'][0], tableLocations['environment'][1])


    if vName == 'Spiral':
        if msCardOnTable[0].CardNumber == "39015a": # Stage 1 main scheme
            revealCardOnSetup("The Search for Spiral", "39016", ssX, ssY)
            envCards = [c for c in encounterDeck() if (c.Type == "environment" and lookForAttribute(c, "Show"))]
            for c in envCards:
                c.moveTo(sideDeck())
            rndCard = sideDeck().random()
            rndCard.moveToTable(tableLocations['environment'][0], tableLocations['environment'][1])
            corneredCard = [c for c in encounterDeck() if (c.CardNumber == "39017")]
            corneredCard[0].moveTo(sideDeck())
            update()
            sideDeck().shuffle


    if vName == 'Mojo':
        if msCardOnTable[0].CardNumber == "39025a": # Stage 1 main scheme
            revealCardOnSetup("Wheel of Genres (Spinning)", "39026a", tableLocations['environment'][0], tableLocations['environment'][1])


    if vName == 'Unus':
        if msCardOnTable[0].CardNumber == "45062a": # Stage 1 main scheme
            revealCardOnSetup("Gene Pool", "45071", ssX, ssY)


    if vName == 'Four Horsemen':
        if msCardOnTable[0].CardNumber == "45085a": # Stage 1 main scheme
            loop = len(getPlayers())
            while loop > 0:
                ssCards = sorted(filter(lambda card: card.Type == "side_scheme" and card.Owner == "four_horsemen", encounterDeck()), key=lambda c: c.CardNumber)
                randomScheme = rnd(0, len(ssCards)-1)
                ssCards[randomScheme].moveToTable(tableLocations['mainSchemeCentered'][0]+80*loop, tableLocations['villain'][1]+100)
                loop -= 1


    if vName == 'Apocalypse':
        if msCardOnTable[0].CardNumber == "45103a": # Stage 1 main scheme
            revealCardOnSetup("Heart of the Empire", "45104a", ssX, ssY, isAttachment=False, inSideDeck=True)
            # The first player reveals a random, set-aside [[Prelate]] minion
            minionCards = filter(lambda card: card.Type == "minion", sideDeck())
            randomMinion = rnd(0, len(minionCards)-1)
            minionCards[randomMinion].moveToTable(playerX(0), 0)
            minionCards[randomMinion].alternate = "b"


    if vName == 'Dark Beast':
        if msCardOnTable[0].CardNumber == "45121a" and gameDifficulty == "1": # Stage 1 main scheme
            revealCardOnSetup("High-Tech Goggles", "45122", vilX-15, vilY+5, isAttachment=True)
        for c in table:
            if c.Type == 'environment' and lookForAttribute(c, "Setting."):
                c.moveTo(encounterDiscardDeck())
        shuffleSetIntoEncounter(sideDeck(), x = 0, y = 0, random = True)


    if vName == 'Enchantress':
        if msCardOnTable[0].CardNumber == "55004a": # Stage 1 main scheme
            # Hypnotic Gaze attached to each player
            for i in range(0, len(getPlayers())):
                attCards = filter(lambda card: card.Type == "attachment", sideDeck())
                rndCard = rnd(0, len(attCards)-1)
                attCards[rndCard].moveToTable(playerX(i), -70)

        if vCardOnTable[0].CardNumber == "55002" and gameDifficulty == "0": # Enchantress II
            c = revealCardOnSetup("Future of Despair", "55006", ssX, ssY, isAttachment=False, inSideDeck=True)
            addMarker(c, 0, 0, 5 * len(getPlayers()))

        if vCardOnTable[0].CardNumber == "55003" and gameDifficulty == "1": # Enchantress II
            c = revealCardOnSetup("Future of Despair", "55006", ssX, ssY, isAttachment=False, inSideDeck=True)
            addMarker(c, 0, 0, 6 * len(getPlayers()))


    """
    Specific instructions for the villain (fanmade).
    """
    # The Gardener (Guardians of The Flarking Galaxy), stage II, When Revealed.
    # Runs at setup in expert mode, at the stage advance in standard mode.
    # Origine : Merlin - scenario The Gardener (2026-12-20).
    if vName == 'The Gardener':
        if vCardOnTable[0].CardNumber == "502102": # The Gardener II
            gardenerReclaim(ssX, ssY)

    if vName == 'Kraven (by Nugget)':
        if vCardOnTable[0].CardNumber == "500185": # Kraven II
            revealCardOnSetup("Tooth Necklace", "500194", vilX-15, vilY+5, isAttachment=True)