// The short texts the player reads, in Italian and English side by side: Texts::NotEnoughMoney(bItalian). A new text goes here, under the
// file that shows it. Sentences with something inside (FString::Printf) and what people say stay in their own files, both languages together.
// Text in \u notation: the accented letters and signs that the compiler could misread.
#pragma once

#include "CoreMinimal.h"

struct FTwoLanguages
{
	const TCHAR* Italian;
	const TCHAR* English;
	constexpr const TCHAR* operator()(bool bItalian) const { return bItalian ? Italian : English; }
};

namespace Texts
{
	// more than one file
	inline constexpr FTwoLanguages TalkKey{TEXT("G: parla"), TEXT("G: talk")};
	inline constexpr FTwoLanguages NotEnoughMoney{TEXT("Non hai abbastanza soldi"), TEXT("Not enough money")};
	inline constexpr FTwoLanguages Stop{TEXT("  |  Fermata: "), TEXT("  |  Stop: ")};
	inline constexpr FTwoLanguages NextStop{TEXT("  |  Prossima fermata: "), TEXT("  |  Next stop: ")};
	inline constexpr FTwoLanguages GetOffKey{TEXT("  |  E: scendi"), TEXT("  |  E: get off")};

	// CarGarage
	inline constexpr FTwoLanguages SportsCar{TEXT("Sportiva"), TEXT("Sports car")};

	// CityActivities
	inline constexpr FTwoLanguages SwimKeys{TEXT("A e D, a turno: nuota!"), TEXT("A and D in turn: swim!")};
	inline constexpr FTwoLanguages AimKey{TEXT("F quando il segno \u00E8 nel verde"), TEXT("F when the mark is in the green")};
	inline constexpr FTwoLanguages Scored{TEXT("segnati"), TEXT("scored")};
	inline constexpr FTwoLanguages KebabEaten{TEXT("Buono! Per tre minuti corri pi\u00F9 forte"), TEXT("Tasty! For three minutes you run faster")};
	inline constexpr FTwoLanguages SaunaDone{TEXT("Che caldo! Ora stai benissimo"), TEXT("So hot! Now you feel great")};
	inline constexpr FTwoLanguages YouLitACandle{TEXT("Hai acceso una candela"), TEXT("You lit a candle")};
	inline constexpr FTwoLanguages BookRead{TEXT("Un bel libro: \u00E8 passata un'ora"), TEXT("A good book: an hour has gone by")};
	inline constexpr FTwoLanguages NewRecord{TEXT("record!"), TEXT("a record!")};
	inline constexpr FTwoLanguages OldRecord{TEXT("record"), TEXT("best")};

	// CityTrafficBuses
	inline constexpr FTwoLanguages EndOfTheLine{TEXT("Capolinea"), TEXT("End of the line")};
	inline constexpr FTwoLanguages TakeBusKey{TEXT("E: sali sul "), TEXT("E: take the ")};

	// GttTram
	inline constexpr FTwoLanguages AtEndOfTheLine{TEXT("  |  Capolinea"), TEXT("  |  End of the line")};
	inline constexpr FTwoLanguages TakeTramKey{TEXT("E: sali sul tram "), TEXT("E: take tram ")};

	// PoliceHelicopter
	inline constexpr FTwoLanguages HelicopterSeesYou{TEXT("L'elicottero ti vede: cerca un tetto"), TEXT("The helicopter sees you: find a roof")};
	inline constexpr FTwoLanguages HelicopterLooks{TEXT("L'elicottero ti sta cercando"), TEXT("The helicopter is looking for you")};

	// Racket
	inline constexpr FTwoLanguages DefendYourself{TEXT("Difenditi!"), TEXT("Defend yourself!")};

	// RoofTrack
	inline constexpr FTwoLanguages LapOfTheLingotto{TEXT("Giro del Lingotto:"), TEXT("Lap of the Lingotto:")};
	inline constexpr FTwoLanguages BestTime{TEXT("  record!"), TEXT("  best time!")};
	inline constexpr FTwoLanguages RoofTrack{TEXT("Pista sul tetto"), TEXT("Roof track")};
	inline constexpr FTwoLanguages CrossTheWhiteLine{TEXT("Passa sulla linea bianca: un giro in"), TEXT("Cross the white line: a lap in")};
	inline constexpr FTwoLanguages BestLapOfTheRoof{TEXT("Record del tetto:"), TEXT("Best lap of the roof:")};

	// ShopInteriors
	inline constexpr FTwoLanguages GoodsPutBack{TEXT("Hai rimesso a posto quello che non hai pagato"), TEXT("You put back what you had not paid for")};
	inline constexpr FTwoLanguages ReportSigned{TEXT("Verbale firmato: la polizia non ti cerca pi\u00F9"), TEXT("Report signed: the police are no longer looking for you")};
	inline constexpr FTwoLanguages ThankYou{TEXT("Pagato, grazie e arrivederci!"), TEXT("Paid, thank you and goodbye!")};
	inline constexpr FTwoLanguages Tomorrow{TEXT("domani "), TEXT("tomorrow ")};

	// StreetHud
	inline constexpr FTwoLanguages Snow{TEXT("  neve"), TEXT("  snow")};
	inline constexpr FTwoLanguages Rain{TEXT("  pioggia"), TEXT("  rain")};
	inline constexpr FTwoLanguages KeysOnFoot{TEXT("E: sali sull'auto vicina   Maiusc: corri   Mouse: colpisci, mira   Q: arma"), TEXT("E: take the nearest car   Shift: run   Mouse: strike, aim   Q: weapon")};
	inline constexpr FTwoLanguages KeysInCar{TEXT("E: scendi (da fermo)   Mouse: guarda   C: telecamera   X: dietro"), TEXT("E: get out (when stopped)   Mouse: look   C: camera   X: behind")};
	inline constexpr FTwoLanguages KeysAlways{TEXT("Esc: menu   T: un'ora avanti   P: pioggia   R: radio   V: suono"), TEXT("Esc: menu   T: one hour later   P: rain   R: radio   V: sound")};

	// StreetHudMessages
	inline constexpr FTwoLanguages Fourth{TEXT("quarto"), TEXT("fourth")};
	inline constexpr FTwoLanguages Third{TEXT("terzo"), TEXT("third")};
	inline constexpr FTwoLanguages Second{TEXT("secondo"), TEXT("second")};
	inline constexpr FTwoLanguages First{TEXT("primo"), TEXT("first")};
	inline constexpr FTwoLanguages RaceGate{TEXT("Corsa, tappa"), TEXT("Race, gate")};
	inline constexpr FTwoLanguages LosePoliceComeBack{TEXT("Semina la polizia, poi torna al covo"), TEXT("Lose the police, then come back to the hideout")};
	inline constexpr FTwoLanguages LosePoliceGetTo{TEXT("Semina la polizia e vai al covo in"), TEXT("Lose the police and get to the hideout in")};
	inline constexpr FTwoLanguages Crate{TEXT("Cassa"), TEXT("Crate")};
	inline constexpr FTwoLanguages TakeThePassengerTo{TEXT("Porta il passeggero in"), TEXT("Take the passenger to")};
	inline constexpr FTwoLanguages DeliverTo{TEXT("Consegna in"), TEXT("Deliver to")};
	inline constexpr FTwoLanguages TheHeistIsDone{TEXT("Colpo riuscito!"), TEXT("The heist is done!")};
	inline constexpr FTwoLanguages RaceOver{TEXT("Corsa finita"), TEXT("Race over")};
	inline constexpr FTwoLanguages PassengerThere{TEXT("Passeggero arrivato!"), TEXT("Passenger there!")};
	inline constexpr FTwoLanguages Delivered{TEXT("Consegna fatta!"), TEXT("Delivered!")};
	inline constexpr FTwoLanguages FourthNoPrize{TEXT("Quarto: niente premio"), TEXT("Fourth: no prize")};
	inline constexpr FTwoLanguages HeistOverTheyCaughtYou{TEXT("Colpo fallito: ti hanno preso"), TEXT("Heist over: they caught you")};
	inline constexpr FTwoLanguages TooLate{TEXT("Troppo tardi"), TEXT("Too late")};
	inline constexpr FTwoLanguages ParcelToPickUpIn{TEXT("Pacco da ritirare in"), TEXT("Parcel to pick up in")};
	inline constexpr FTwoLanguages PassengerWaitingIn{TEXT("Cliente per un passaggio in"), TEXT("Passenger waiting in")};
	inline constexpr FTwoLanguages RaceFrom{TEXT("Corsa da"), TEXT("Race from")};
	inline constexpr FTwoLanguages HeistIn{TEXT("Un colpo: ti aspettano in"), TEXT("A heist: they wait for you in")};
	inline constexpr FTwoLanguages YourBusiness{TEXT("tuo"), TEXT("yours")};
	inline constexpr FTwoLanguages AMinute{TEXT("al minuto"), TEXT("a minute")};
	inline constexpr FTwoLanguages BuyKey{TEXT("B: compra"), TEXT("B: buy")};
	inline constexpr FTwoLanguages NoWeaponsHere{TEXT("Qui le armi restano in tasca"), TEXT("Here weapons stay in the pocket")};
	inline constexpr FTwoLanguages ItIsFull{TEXT("\u00C8 pieno"), TEXT("It is full")};
	inline constexpr FTwoLanguages PutAwayKey{TEXT("B: metti via l'auto (da fermo)"), TEXT("B: put the car away (when stopped)")};
	inline constexpr FTwoLanguages Takings{TEXT("Incasso"), TEXT("Takings")};
	inline constexpr FTwoLanguages MechanicIn{TEXT("Meccanico in"), TEXT("Mechanic in")};
	inline constexpr FTwoLanguages CarMended{TEXT("Auto riparata"), TEXT("Car mended")};
	inline constexpr FTwoLanguages Ramps{TEXT("rampe"), TEXT("ramps")};
	inline constexpr FTwoLanguages Jump{TEXT("Salto di"), TEXT("Jump:")};
	inline constexpr FTwoLanguages NiceSlide{TEXT("Bella derapata!"), TEXT("Nice slide!")};

	// StreetHudPlayer
	inline constexpr FTwoLanguages Slide{TEXT("Derapata"), TEXT("Slide")};
	inline constexpr FTwoLanguages YouFainted{TEXT("Sei svenuto"), TEXT("You fainted")};
	inline constexpr FTwoLanguages InFrontOfTheSantuario{TEXT("davanti al Santuario"), TEXT("in front of the Santuario")};
	inline constexpr FTwoLanguages StoppedByThePolice{TEXT("Fermato dalla polizia"), TEXT("Stopped by the police")};

	// Weaponry
	inline constexpr FTwoLanguages GianduiottoGunShop{TEXT("Armeria del Gianduiotto"), TEXT("Gianduiotto gun shop")};
	inline constexpr FTwoLanguages YouHaveIt{TEXT("(ce l'hai)"), TEXT("(yours)")};
	inline constexpr FTwoLanguages Ammunition{TEXT("Colpi per"), TEXT("Ammunition,")};
	inline constexpr FTwoLanguages ArmouredVest{TEXT("Giubbotto antiproiettile"), TEXT("Armoured vest")};
}
