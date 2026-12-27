#include "PeopleTalk.h"

namespace
{
	struct FLine
	{
		const TCHAR* Italian;
		const TCHAR* English;
	};

	FSaid Say(const FLine& Line, bool bLast = false) { return {Line.Italian, Line.English, bLast}; }

	// the first words, by character
	const FLine Hello[int32(ECharacter::Num)][3] = {
		{{TEXT("Buongiorno! Che bello scambiare due parole."), TEXT("Good morning! How nice to have a chat.")},
			{TEXT("Ciao! Tutto bene?"), TEXT("Hi! All good?")},
			{TEXT("Ehilà! Bella Santa Rita, vero?"), TEXT("Hey there! Santa Rita is lovely, isn't it?")}},
		{{TEXT("Che c'è? Non compro niente."), TEXT("What is it? I'm not buying anything.")},
			{TEXT("Sì? Dica, ma in fretta."), TEXT("Yes? Go on, but quickly.")},
			{TEXT("Un'altra persona che chiede qualcosa..."), TEXT("Someone else asking for something...")}},
		{{TEXT("Oh... salve."), TEXT("Oh... hello.")}, {TEXT("Dice a me?"), TEXT("Are you talking to me?")}, {TEXT("Ehm, buongiorno."), TEXT("Um, good morning.")}},
		{{TEXT("Oh, finalmente qualcuno con cui parlare!"), TEXT("Oh, someone to talk to at last!")},
			{TEXT("Buongiorno! Ha sentito l'ultima?"), TEXT("Good morning! Have you heard the latest?")},
			{TEXT("Guardi, le racconto una cosa..."), TEXT("Listen, let me tell you something...")}},
		{{TEXT("Scusi, vado di fretta!"), TEXT("Sorry, I'm in a hurry!")},
			{TEXT("Un secondo solo, eh."), TEXT("Just one second, right?")},
			{TEXT("Perdo il tram, mi dica."), TEXT("I'll miss my tram, go on.")}},
		{{TEXT("Ti serve qualcosa? Io conosco tutti, qui."), TEXT("Need something? I know everyone here.")},
			{TEXT("Ciao, capo."), TEXT("Hello, boss.")},
			{TEXT("Ti ho già visto da queste parti."), TEXT("I've seen you around here.")}}};

	const FLine Bye[int32(ECharacter::Num)] = {{TEXT("Buona giornata, a presto!"), TEXT("Have a good day, see you!")},
		{TEXT("Adesso basta, ho da fare."), TEXT("That's enough, I've got things to do.")}, {TEXT("Io... dovrei andare."), TEXT("I... should get going.")},
		{TEXT("Mi fermerei ancora, ma si fa tardi. Alla prossima!"), TEXT("I'd stay longer, but it's getting late. Until next time!")},
		{TEXT("Devo proprio scappare!"), TEXT("I really must run!")}, {TEXT("Ci vediamo in giro. E tu non mi hai visto."), TEXT("See you around. And you haven't seen me.")}};

	const FLine Scared[3] = {{TEXT("Non mi faccia del male!"), TEXT("Don't hurt me!")}, {TEXT("Stia lontano, chiamo la polizia!"), TEXT("Stay away, I'm calling the police!")},
		{TEXT("Aiuto!"), TEXT("Help!")}};

	const FLine Doing[int32(EErrand::Num)] = {{TEXT("Faccio due passi, che fa bene."), TEXT("I'm just taking a walk, it does you good.")},
		{TEXT("Vado al lavoro, come tutti i giorni."), TEXT("I'm on my way to work, same as every day.")},
		{TEXT("Oggi interrogano, e io non ho studiato."), TEXT("There's a test today, and I haven't studied.")},
		{TEXT("Ho fatto la spesa: i prezzi salgono sempre."), TEXT("I've done the shopping: prices keep going up.")},
		{TEXT("Il cane? È buonissimo, vuole solo giocare."), TEXT("The dog? A sweetheart, only wants to play.")},
		{TEXT("Piano, che si è appena addormentato."), TEXT("Softly, the baby has just fallen asleep.")},
		{TEXT("Ancora due chilometri... e poi... basta."), TEXT("Two more kilometres... and then... I'm done.")},
		{TEXT("In bici si arriva sempre prima."), TEXT("You always get there sooner by bike.")},
		{TEXT("Ero al telefono, ma dimmi pure."), TEXT("I was on the phone, but go ahead.")}};
}

const TCHAR* PeopleTalk::Name(ECharacter Character, bool bItalian)
{
	static const FLine Names[int32(ECharacter::Num)] = {{TEXT("allegro"), TEXT("cheerful")}, {TEXT("brontolone"), TEXT("grumpy")}, {TEXT("timido"), TEXT("shy")},
		{TEXT("chiacchierone"), TEXT("chatty")}, {TEXT("di fretta"), TEXT("in a hurry")}, {TEXT("furbo"), TEXT("sly")}};
	return bItalian ? Names[int32(Character)].Italian : Names[int32(Character)].English;
}

FSaid PeopleTalk::Answer(ECharacter Character, int32 Turn, const FCityDay& Day, float Hour, float Rain, EErrand Errand, bool bAfraid, int32 Seed)
{
	const int32 Who = int32(Character);
	auto Pick = [&](int32 What, int32 Of) { return FMath::Min(Of - 1, int32(CityCalendar::Chance(Day.Index, Seed, What) * Of)); };
	if (bAfraid)
	{
		return Say(Scared[Pick(50, 3)], true);
	}
	const bool bShort = Character == ECharacter::Hurried || Character == ECharacter::Shy;
	if (Turn >= (bShort ? 3 : 4))
	{
		return Say(Bye[Who], true);
	}
	if (Turn == 0)
	{
		FSaid Said = Say(Hello[Who][Pick(51, 3)]);
		if (Day.Italian && Character != ECharacter::Grumpy)
		{
			Said = {FString::Printf(TEXT("Buona festa! Oggi è %s."), Day.Italian), FString::Printf(TEXT("Happy holiday! Today is %s."), Day.English)};
		}
		else if (Hour >= 18.f || Hour < 5.f)
		{
			Said.Italian.ReplaceInline(TEXT("uongiorno"), TEXT("uonasera"));
			Said.English.ReplaceInline(TEXT("ood morning"), TEXT("ood evening"));
		}
		return Said;
	}
	if (Turn == 1)
	{
		// what everybody speaks of: the weather, when there is something to say; else what they are doing
		const float T = CityCalendar::Temperature(Day, Hour);
		const bool bGrumbles = Character == ECharacter::Grumpy;
		if (Rain > 0.3f && Day.bSnow)
		{
			return Say(bGrumbles ? FLine{TEXT("Nevica, e nessuno che spala i marciapiedi."), TEXT("It's snowing, and nobody clears the pavements.")}
								 : FLine{TEXT("Nevica! Mi sento di nuovo un bambino."), TEXT("It's snowing! It takes me back to my childhood.")});
		}
		if (Rain > 0.3f)
		{
			return Say(bGrumbles ? FLine{TEXT("Piove, governo ladro."), TEXT("Rain again. Blame the government.")} : FLine{TEXT("Che acqua! Almeno pulisce l'aria."), TEXT("What a downpour! At least it cleans the air.")});
		}
		if (T > 30.f)
		{
			return Say(Day.Month == 8 ? FLine{TEXT("Con questa afa sono andati tutti al mare. Beati loro."), TEXT("In this heat everyone has gone to the seaside. Lucky them.")}
									  : FLine{TEXT("Si muore di caldo. Io cerco solo l'ombra."), TEXT("It's boiling. I'm just looking for some shade.")});
		}
		if (T < 2.f)
		{
			return Say({TEXT("Fa un freddo cane. Una cioccolata calda, e passa tutto."), TEXT("It's freezing. A hot chocolate, and all is well.")});
		}
		if (Day.Month == 12 && Day.Date >= 8 && Day.Date <= 24)
		{
			return Say({TEXT("Ha visto le luci? E io devo ancora fare tutti i regali."), TEXT("Have you seen the lights? And I still have all the presents to buy.")});
		}
		if (CityCalendar::IsMatch(Day))
		{
			return Say({TEXT("Oggi gioca il Toro: la voce l'ho già persa."), TEXT("Toro are playing today: I've already lost my voice.")});
		}
		if (CityCalendar::Autumn(Day.Index) > 0.4f && CityCalendar::Bare(Day.Index) < 0.7f && Day.Month > 6 && Pick(52, 2))
		{
			return Say({TEXT("Guardi che colori hanno preso gli alberi."), TEXT("Look at the colours of the trees.")});
		}
		return Say(Doing[int32(Errand)]);
	}
	// something true
	const FCityDay Next = CityCalendar::Get(Day.Index + 1);
	int32 ToMatch = 0;
	while (ToMatch < 8 && !CityCalendar::IsMatch(CityCalendar::Get(Day.Index + ToMatch)))
	{
		++ToMatch;
	}
	const int32 Topic = (Pick(53, 4) + Turn) % 4;
	if (Next.Italian)
	{
		return {FString::Printf(TEXT("Domani è festa, è %s: uffici chiusi."), Next.Italian), FString::Printf(TEXT("Tomorrow is a holiday, %s: offices are closed."), Next.English)};
	}
	if (Topic == 0 && ToMatch < 8)
	{
		return ToMatch == 0 ? Say({TEXT("Si gioca alle tre, al Grande Torino. Ci sarà il pienone."), TEXT("Kick-off is at three, at the Grande Torino. It will be packed.")})
							: Say({TEXT("Domenica alle tre il Toro gioca in casa: meglio lasciare l'auto."), TEXT("On Sunday at three Toro play at home: better leave the car.")});
	}
	if (Topic == 1)
	{
		return CityCalendar::IsMarket(Day, Hour) ? Say({TEXT("In corso Sebastopoli c'è il mercato: la frutta è ottima."), TEXT("The market is on in corso Sebastopoli: the fruit is excellent.")})
												 : Say({TEXT("Il mercato di corso Sebastopoli c'è dal lunedì al sabato, dalle sette."), TEXT("The market in corso Sebastopoli is on from Monday to Saturday, from seven.")});
	}
	if (Topic == 2)
	{
		return Say({TEXT("Se il tempo tiene, al parco di piazza d'Armi c'è sempre una partitella."), TEXT("If the weather holds, there's always a kickabout in the piazza d'Armi park.")});
	}
	const int32 Low = FMath::RoundToInt(Next.Lowest), High = FMath::RoundToInt(Next.Highest);
	const bool bWet = Next.RainTo > Next.RainFrom;
	return {FString::Printf(TEXT("Domani %s, da %d a %d gradi."), bWet ? (Next.bSnow ? TEXT("nevica") : TEXT("piove")) : TEXT("non piove"), Low, High),
		FString::Printf(TEXT("Tomorrow %s, from %d to %d degrees."), bWet ? (Next.bSnow ? TEXT("it will snow") : TEXT("it will rain")) : TEXT("it stays dry"), Low, High)};
}
