// The neighbours: sixteen people one meets again. Each has a name, a trade, a face, a character and a block of streets, and is about at the
// same hours of the same days; everybody else in the street (City/CityPeople) is somebody new each time.
//
// Greet them (G) on different days and they get to know the player: they introduce themselves, then greet, then tell something of their
// own, and from the third day on they have a small present once a day. Who knows the player is kept in a save game of its own.
//
// Invented details: all of it. First names only; none of them is a real person of the district.
#pragma once

#include "CityCalendar.h"
#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "PeopleTalk.h"
#include "Neighbours.generated.h"

UCLASS()
class UNeonTorinoNeighbours : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TArray<int32> Days; // how many different days each one has been greeted on
	UPROPERTY()
	TArray<int32> LastDay; // of the calendar, -1 never
};

struct FNeighbour
{
	const TCHAR* Name;
	const TCHAR* TradeItalian;
	const TCHAR* TradeEnglish;
	int32 Look, Clothes; // City/WalkingBody
	ECharacter Character;
	float East, South; // m: their block
	// about from..to on weekdays, then on Saturdays and Sundays; the same twice for none
	float From, To, FreeFrom, FreeTo;
	EErrand Errand, FreeErrand;
	const TCHAR* StoryItalian;
	const TCHAR* StoryEnglish;
	const TCHAR* GiftItalian;
	const TCHAR* GiftEnglish;
	int32 Euros;	// what the present is worth
	float Health;	// or how good it is for one
};

namespace Neighbours
{
	constexpr int32 Num = 16;
	const FNeighbour& Get(int32 Index);
	// on the street at this hour? What for?
	bool IsAbout(int32 Index, const FCityDay& Day, float Hour, float Rain, EErrand& Errand);
	// the first thing they say today to someone they have met on Days other days
	FSaid Greeting(int32 Index, int32 Days);
	FSaid Story(int32 Index);
}
