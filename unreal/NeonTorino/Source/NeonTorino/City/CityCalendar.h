// The diary of the city: what each of the 365 days of the year is like. Everything is worked out from the number of the day (and the
// hour), never drawn at random while playing: a day comes back the same after a year, and no two of them are alike. Nothing is saved but
// which day it is.
//
// Real data: averages of Turin (Caselle airport, 1991-2020, climatestotravel.com): lowest and highest temperature, days of rain for each
// month; the holidays of Italy and San Giovanni, patron of Turin;
// hours of the market of Santa Rita (guidatorino.com).
// Invented details: the weather of the single days, drawn so that a month has its usual number of wet ones; the year is 2027; Torino
// plays at home every Sunday of the season at three in the afternoon; how many people go out and what for,
// at each hour and in each weather.
#pragma once

#include "CoreMinimal.h"

struct FCityDay
{
	int32 Index = 0;				// 0 = 1 January … 364
	int32 Month = 1, Date = 1;		// 1…12, 1…31
	int32 Weekday = 0;				// 0 Monday … 6 Sunday
	const TCHAR* Italian = nullptr; // name of the holiday, null on the other days
	const TCHAR* English = nullptr;
	float Lowest = 0.f, Highest = 0.f; // degrees Celsius
	float RainFrom = -1.f, RainTo = -1.f; // hours; -1: dry
	float Haze = 0.f;				// 0…1, thick on still winter mornings
	bool bSnow = false;				// what falls is snow
};

// what someone in the street is about
enum class EErrand : uint8
{
	Stroll,
	Work,	// briefcase, in a hurry
	School, // backpack
	Shop,	// bags
	Dog,
	Pram,
	Run,
	Bike,
	Phone,
	Num
};

namespace CityCalendar
{
	constexpr int32 Days = 365;
	constexpr int32 FirstDay = 288; // Saturday 16 October: the game begins in autumn

	FCityDay Get(int32 Index);
	bool IsFeast(const FCityDay& Day);	  // Sunday or holiday: offices and schools are closed
	bool IsSchool(const FCityDay& Day);	  // lessons are held
	bool IsMatch(const FCityDay& Day);	  // Torino plays at home
	bool IsMarket(const FCityDay& Day, float Hour);
	float Kickoff();					  // hour of the match
	float Temperature(const FCityDay& Day, float Hour);
	float Sun(int32 Index);				  // declination in degrees
	float Noon(int32 Index);			  // hour when the sun is highest, with summer time
	float Autumn(int32 Index);			  // 0 green leaves … 1 yellow and brown; -1 the light green of spring
	float Lying(int32 Index);			  // snow on the ground at midnight, 0…1: what fell in the days before and has not melted
	float Snowline(int32 Index);		  // metres: the mountains are white above it
	float Bare(int32 Index);			  // 0 all the leaves … 1 none
	FString Name(const FCityDay& Day, bool bItalian); // "sab 16 ottobre"

	// how many people are about, 0…1.2 of the usual: less at night, in the rain, in the cold, in the heat, in August
	float Crowd(const FCityDay& Day, float Hour, float Rain);
	// what one of them is doing; Dice 0…1
	EErrand Errand(const FCityDay& Day, float Hour, float Rain, float Dice);

	// a number from 0 to 1 that depends only on what is asked: day, who or where, which question
	float Chance(int32 Day, int32 Who, int32 What);
}
