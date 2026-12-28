#include "Neighbours.h"

namespace
{
	using E = EErrand;
	using C = ECharacter;
	const FNeighbour All[Neighbours::Num] = {
		{TEXT("Renata"), TEXT("sarta"), TEXT("a dressmaker"), 1, 3, C::Chatty, -72, 115, 8.5f, 11.5f, 9.5f, 12.f, E::Shop, E::Shop,
			TEXT("Cucio da quarant'anni: le maglie del Toro le ho rammendate tutte io."), TEXT("I have been sewing for forty years: I mended every Toro shirt around here."),
			TEXT("Le ho sistemato la giacca: ora sta dritta."), TEXT("I fixed your jacket: now it hangs straight."), 0, 20.f},
		{TEXT("Gino"), TEXT("tranviere in pensione"), TEXT("a retired tram driver"), 3, 1, C::Grumpy, 84, 36, 7.f, 10.5f, 8.f, 11.f, E::Dog, E::Dog,
			TEXT("Ho guidato il 4 per trent'anni. Allora s\u00EC che arrivava in orario."), TEXT("I drove the number 4 for thirty years. In those days it was on time."),
			TEXT("Tenga, dieci euro per un caff\u00E8. E non dica in giro che sono gentile."), TEXT("Here, ten euros for a coffee. And don't tell anyone I am kind."), 10, 0.f},
		{TEXT("Amina"), TEXT("infermiera"), TEXT("a nurse"), 4, 2, C::Hurried, 92, -124, 6.f, 8.f, 17.f, 19.f, E::Work, E::Shop,
			TEXT("Faccio i turni in ospedale: di notte Torino \u00E8 tutta un'altra citt\u00E0."), TEXT("I work shifts at the hospital: at night Turin is another city."),
			TEXT("Fammi vedere quel graffio... ecco, medicato."), TEXT("Let me see that scratch... there, all patched up."), 0, 100.f},
		{TEXT("Beppe"), TEXT("meccanico"), TEXT("a mechanic"), 0, 5, C::Cheerful, -118, -62, 12.f, 14.5f, 10.f, 12.5f, E::Stroll, E::Stroll,
			TEXT("Se la macchina fa un rumore strano, alza la radio. Scherzo! Vai dal meccanico."), TEXT("If the car makes a strange noise, turn up the radio. Just joking! See a mechanic."),
			TEXT("Ti devo venti euro della scommessa sul derby. Eccoli!"), TEXT("I owe you twenty euros for that bet on the derby. Here!"), 20, 0.f},
		{TEXT("Chiara"), TEXT("studentessa"), TEXT("a student"), 7, 0, C::Shy, -192, 290, 7.2f, 8.8f, 15.f, 18.5f, E::School, E::Phone,
			TEXT("Suono il basso. Non... non l'avevo detto a nessuno."), TEXT("I play the bass. I... had not told anyone."),
			TEXT("Ho due focacce... ne vuoi una?"), TEXT("I have two focaccias... do you want one?"), 0, 25.f},
		{TEXT("Osvaldo"), TEXT("ex operaio della FIAT"), TEXT("a former FIAT worker"), 6, 4, C::Chatty, -242, 450, 9.f, 12.f, 9.f, 12.f, E::Stroll, E::Stroll,
			TEXT("Al Lingotto le macchine salivano fino al tetto. Ci ho lavorato anch'io."), TEXT("At the Lingotto the cars went all the way up to the roof. I worked there too."),
			TEXT("Prenda questi gianduiotti, li compro sempre in pi\u00F9."), TEXT("Take these gianduiotti, I always buy too many."), 0, 30.f},
		{TEXT("Sara"), TEXT("mamma di due gemelli"), TEXT("a mother of twins"), 1, 6, C::Cheerful, -50, 176, 10.f, 12.5f, 10.f, 13.f, E::Pram, E::Pram,
			TEXT("Uno dorme quando l'altro si sveglia. Io cammino, cos\u00EC dormono tutti e due."), TEXT("One sleeps when the other wakes. I walk, so that they both sleep."),
			TEXT("Ho sempre una merenda in borsa: tieni!"), TEXT("I always have a snack in the bag: here!"), 0, 20.f},
		{TEXT("Diego"), TEXT("corridore"), TEXT("a runner"), 2, 2, C::Hurried, -222, 724, 6.5f, 8.5f, 8.f, 11.f, E::Run, E::Run,
			TEXT("Preparo la maratona di Torino. O almeno ci provo!"), TEXT("I am training for the Turin marathon. Or trying to!"),
			TEXT("Prendi una barretta, serve pi\u00F9 a te!"), TEXT("Take an energy bar, you need it more!"), 0, 35.f},
		{TEXT("Marisa"), TEXT("maestra"), TEXT("a teacher"), 1, 1, C::Cheerful, 112, -196, 16.f, 18.5f, 16.f, 18.f, E::Shop, E::Stroll,
			TEXT("Met\u00E0 del quartiere \u00E8 passata dalla mia classe. L'altra met\u00E0 dalla mia pagella."), TEXT("Half the district went through my class. The other half through my marks."),
			TEXT("Un bravo merita un premio: ecco una mela."), TEXT("Well done deserves a prize: here is an apple."), 0, 15.f},
		{TEXT("Ivan"), TEXT("corriere in bicicletta"), TEXT("a bicycle courier"), 7, 3, C::Hurried, 1, -247, 11.5f, 14.5f, 18.5f, 21.5f, E::Bike, E::Bike,
			TEXT("Venti consegne al giorno. Le salite? A Santa Rita non esistono, per fortuna!"), TEXT("Twenty deliveries a day. Hills? None in Santa Rita, luckily!"),
			TEXT("Una mancia doppia oggi: facciamo a met\u00E0!"), TEXT("Double tip today: let's split it!"), 15, 0.f},
		{TEXT("Teresa"), TEXT("la nonna del palazzo"), TEXT("everybody's grandmother"), 6, 7, C::Chatty, 19, 210, 8.f, 10.5f, 8.f, 9.5f, E::Shop, E::Stroll,
			TEXT("Il mercoled\u00EC faccio gli agnolotti per tutta la scala."), TEXT("On Wednesdays I make agnolotti for the whole staircase."),
			TEXT("Sei magro! Mangia un po' di agnolotti."), TEXT("You are too thin! Have some agnolotti."), 0, 60.f},
		{TEXT("Fabio"), TEXT("tifoso del Toro"), TEXT("a Toro supporter"), 5, 4, C::Grumpy, -174, 484, 18.f, 20.5f, 11.f, 14.5f, E::Phone, E::Stroll,
			TEXT("Vengo allo stadio da quando avevo sei anni. Soffro da allora."), TEXT("I have been going to the stadium since I was six. I have suffered since then."),
			TEXT("Abbiamo vinto! Offro io: tieni cinque euro."), TEXT("We won! My treat: here are five euros."), 5, 0.f},
		{TEXT("Lucia"), TEXT("fotografa"), TEXT("a photographer"), 4, 5, C::Shy, 55, -175, 16.5f, 19.f, 9.f, 11.5f, E::Phone, E::Phone,
			TEXT("Aspetto la luce giusta sulle Alpi. Nelle giornate d'inverno si vede il Monviso."), TEXT("I am waiting for the right light on the Alps. On winter days one can see Monviso."),
			TEXT("Ti ho fatto una foto, ieri. Ho venduto la stampa: questi sono tuoi."), TEXT("I took a picture of you. I sold the print: this is yours."), 12, 0.f},
		{TEXT("Walter"), TEXT("uno che sa sempre tutto"), TEXT("one who always knows"), 0, 6, C::Sly, -460, -190, 17.f, 21.f, 17.f, 22.f, E::Stroll, E::Stroll,
			TEXT("Io non ho visto niente. Ma se avessi visto, saprei anche dire a che ora."), TEXT("I saw nothing. But if I had, I could even tell you when."),
			TEXT("Diciamo che questi sono caduti da un camion. Venticinque euro."), TEXT("Let's say these fell off a lorry. Twenty-five euros."), 25, 0.f},
		{TEXT("Giulia"), TEXT("veterinaria"), TEXT("a vet"), 1, 7, C::Cheerful, -354, 707, 18.f, 20.f, 9.f, 11.f, E::Dog, E::Dog,
			TEXT("Lui si chiama Bicerin. S\u00EC, come la bevanda."), TEXT("His name is Bicerin. Yes, like the drink."),
			TEXT("Curo cani e gatti, ma un cerotto lo so mettere anche a te."), TEXT("I treat cats and dogs, but I can put a plaster on you too."), 0, 50.f},
		{TEXT("Nadir"), TEXT("panettiere"), TEXT("a baker"), 2, 6, C::Chatty, -485, 30, 13.f, 15.5f, 13.f, 15.f, E::Work, E::Stroll,
			TEXT("Mi sveglio alle tre. Quando voi fate colazione, io ho gi\u00E0 finito la giornata."), TEXT("I get up at three. When you have breakfast, my day is already over."),
			TEXT("Pane di stamattina, ancora croccante."), TEXT("This morning's bread, still crisp."), 0, 30.f},
	};
}

const FNeighbour& Neighbours::Get(int32 Index) { return All[FMath::Clamp(Index, 0, Num - 1)]; }

bool Neighbours::IsAbout(int32 Index, const FCityDay& Day, float Hour, float Rain, EErrand& Errand)
{
	const FNeighbour& One = Get(Index);
	const bool bFree = CityCalendar::IsFeast(Day) || Day.Weekday >= 5;
	Errand = bFree ? One.FreeErrand : One.Errand;
	if (Errand == EErrand::School && !CityCalendar::IsSchool(Day))
	{
		Errand = EErrand::Phone; // no lessons: about all the same
	}
	// a little earlier or later each day; one day in twelve at home, in August away for two weeks, in heavy rain only who must
	const float Shift = 0.6f * (CityCalendar::Chance(Day.Index, Index, 90) - 0.5f);
	const float From = (bFree ? One.FreeFrom : One.From) + Shift, To = (bFree ? One.FreeTo : One.To) + Shift;
	const bool bAway = CityCalendar::Chance(Day.Index, Index, 91) < 0.08f || (Day.Month == 8 && Day.Date >= 8 && Day.Date <= 22 && Index % 3 != 0);
	const bool bMust = Errand == EErrand::Work || Errand == EErrand::School || Errand == EErrand::Dog;
	return !bAway && Hour >= From && Hour < To && (bMust || Rain < 0.6f);
}

FSaid Neighbours::Greeting(int32 Index, int32 Days)
{
	const FNeighbour& One = Get(Index);
	FSaid Said;
	if (Days <= 0)
	{
		Said.Italian = FString::Printf(TEXT("Non ci conosciamo! Piacere, %s, %s."), One.Name, One.TradeItalian);
		Said.English = FString::Printf(TEXT("We have not met! I am %s, %s."), One.Name, One.TradeEnglish);
	}
	else if (Days == 1)
	{
		Said.Italian = TEXT("Ah, di nuovo tu! Come va?");
		Said.English = TEXT("Ah, you again! How are you?");
	}
	else
	{
		Said.Italian = One.GiftItalian;
		Said.English = One.GiftEnglish;
	}
	return Said;
}

FSaid Neighbours::Story(int32 Index)
{
	FSaid Said;
	Said.Italian = Get(Index).StoryItalian;
	Said.English = Get(Index).StoryEnglish;
	return Said;
}
