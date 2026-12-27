// What people in the street say when the player speaks to them (key G, City/CityPeople). Everyone has one of six characters and answers
// from it, from what they are doing, from the day, the hour and the weather (City/CityCalendar) and from what the player has just done.
// The third answer is always something true and useful: tomorrow's weather, the hours of the market, the next match, a holiday to come.
//
// Invented details: characters and lines. No real person is quoted.
#pragma once

#include "CityCalendar.h"
#include "CoreMinimal.h"

enum class ECharacter : uint8
{
	Cheerful,
	Grumpy,
	Shy,
	Chatty,
	Hurried,
	Sly,
	Num
};

struct FSaid
{
	FString Italian, English;
	bool bLast = false; // they go on their way
};

namespace PeopleTalk
{
	// Turn: how many times this person has been spoken to already; Seed: who
	FSaid Answer(ECharacter Character, int32 Turn, const FCityDay& Day, float Hour, float Rain, EErrand Errand, bool bAfraid, int32 Seed);
	const TCHAR* Name(ECharacter Character, bool bItalian);
}
