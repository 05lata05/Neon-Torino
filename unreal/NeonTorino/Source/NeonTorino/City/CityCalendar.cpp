#include "CityCalendar.h"

namespace
{
	constexpr int32 Lengths[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
	// lowest, highest temperature, days of rain (Caselle, 1991-2020)
	constexpr float Climate[12][3] = {{-1.5f, 8.f, 3.f}, {-0.3f, 10.2f, 5.f}, {3.7f, 14.8f, 6.f}, {7.2f, 18.f, 9.f}, {11.6f, 22.2f, 10.f}, {15.5f, 26.4f, 9.f},
		{17.4f, 29.f, 7.f}, {17.1f, 28.6f, 7.f}, {13.3f, 23.9f, 6.f}, {8.9f, 18.1f, 6.f}, {3.5f, 12.2f, 7.f}, {-0.7f, 8.3f, 4.f}};

	struct FFeast
	{
		int32 Month, Date;
		const TCHAR* Italian;
		const TCHAR* English;
	};
	const FFeast Feasts[] = {{1, 1, TEXT("Capodanno"), TEXT("New Year's Day")}, {1, 6, TEXT("Epifania"), TEXT("Epiphany")},
		{3, 28, TEXT("Pasqua"), TEXT("Easter")}, {3, 29, TEXT("Luned\u00EC dell'Angelo"), TEXT("Easter Monday")}, // of 2027
		{4, 25, TEXT("Festa della Liberazione"), TEXT("Liberation Day")}, {5, 1, TEXT("Festa del Lavoro"), TEXT("Labour Day")},
		{6, 2, TEXT("Festa della Repubblica"), TEXT("Republic Day")}, {6, 24, TEXT("San Giovanni"), TEXT("Saint John, patron of Turin")},
		{8, 15, TEXT("Ferragosto"), TEXT("Ferragosto")}, {11, 1, TEXT("Ognissanti"), TEXT("All Saints")}, {12, 8, TEXT("Immacolata"), TEXT("Immaculate Conception")},
		{12, 25, TEXT("Natale"), TEXT("Christmas")}, {12, 26, TEXT("Santo Stefano"), TEXT("Saint Stephen")}};

	int32 Number(int32 Month, int32 Date)
	{
		int32 Index = Date - 1;
		for (int32 M = 1; M < Month; ++M)
		{
			Index += Lengths[M - 1];
		}
		return Index;
	}

	int32 Wrap(int32 Index) { return ((Index % CityCalendar::Days) + CityCalendar::Days) % CityCalendar::Days; }

	// a value of the months, smooth from the middle of one to the middle of the next
	float Smooth(int32 Index, int32 Column)
	{
		int32 M = 0, Left = Index;
		while (Left >= Lengths[M])
		{
			Left -= Lengths[M++];
		}
		const float T = (Left + 0.5f) / Lengths[M] - 0.5f;
		const int32 Other = (M + (T < 0.f ? 11 : 1)) % 12;
		return FMath::Lerp(Climate[M][Column], Climate[Other][Column], FMath::Abs(T));
	}

	// how much a day calls for rain: half of it is shared by a spell of three days, so wet days come together
	float Clouds(int32 Index) { return 0.55f * CityCalendar::Chance(Index / 3, 0, 1) + 0.45f * CityCalendar::Chance(Index, 0, 2); }

	// each month has exactly its usual number of wet days: the ones that call the most
	bool IsWet(int32 Index)
	{
		int32 M = 0, First = 0;
		while (Index >= First + Lengths[M])
		{
			First += Lengths[M++];
		}
		int32 Wetter = 0;
		for (int32 i = First; i < First + Lengths[M]; ++i)
		{
			Wetter += Clouds(i) > Clouds(Index);
		}
		return Wetter < int32(Climate[M][2]);
	}
}

float CityCalendar::Chance(int32 Day, int32 Who, int32 What)
{
	uint32 H = uint32(Day) * 0x9E3779B1u ^ uint32(Who) * 0x85EBCA77u ^ uint32(What) * 0xC2B2AE3Du;
	H ^= H >> 15;
	H *= 0x2C1B3C6Du;
	H ^= H >> 12;
	H *= 0x297A2D39u;
	H ^= H >> 15;
	return float(H >> 8) / 16777216.f;
}

FCityDay CityCalendar::Get(int32 Index)
{
	FCityDay Day;
	Day.Index = Wrap(Index);
	Day.Date = Day.Index + 1;
	while (Day.Date > Lengths[Day.Month - 1])
	{
		Day.Date -= Lengths[Day.Month++ - 1];
	}
	Day.Weekday = (Day.Index + 4) % 7; // 1 January 2027 is a Friday
	for (const FFeast& One : Feasts)
	{
		if (One.Month == Day.Month && One.Date == Day.Date)
		{
			Day.Italian = One.Italian;
			Day.English = One.English;
		}
	}
	const float Mood = (Chance(Day.Index / 4, 0, 3) - 0.5f) * 5.f + (Chance(Day.Index, 0, 4) - 0.5f) * 3.f; // warm and cold spells
	const bool bWet = IsWet(Day.Index);
	Day.Lowest = Smooth(Day.Index, 0) + Mood * 0.8f + (bWet ? 1.f : -0.3f);
	Day.Highest = Smooth(Day.Index, 1) + Mood - (bWet ? 3.f : -0.8f);
	if (bWet)
	{
		// thunderstorms of the late afternoon in summer, long grey rain in the other seasons
		const bool bSummer = Day.Month >= 6 && Day.Month <= 8;
		Day.RainFrom = bSummer ? 15.f + 5.f * Chance(Day.Index, 0, 5) : 20.f * Chance(Day.Index, 0, 5);
		Day.RainTo = FMath::Min(24.f, Day.RainFrom + (bSummer ? 1.f + 1.5f * Chance(Day.Index, 0, 6) : 3.f + 8.f * Chance(Day.Index, 0, 6)));
		Day.bSnow = Day.Highest < 4.5f;
	}
	const bool bWinter = Day.Month >= 11 || Day.Month <= 2;
	Day.Haze = bWinter && !bWet && Chance(Day.Index / 3, 0, 7) < 0.3f ? 0.5f + 0.5f * Chance(Day.Index, 0, 8) : 0.f;
	if ((Day.Month == 7 || Day.Month == 8) && !bWet && Day.Highest > 28.f)
	{
		Day.Haze = 0.18f + 0.22f * Chance(Day.Index, 0, 8); // muggy
	}
	return Day;
}

float CityCalendar::Lying(int32 Index)
{
	float Deep = 0.f;
	for (int32 i = Index - 12; i < Index; ++i)
	{
		const FCityDay Day = Get(i);
		Deep = Day.bSnow ? FMath::Min(1.f, Deep + (Day.RainTo - Day.RainFrom) / 6.f) : Deep * (Day.RainTo > Day.RainFrom ? 0.2f : 1.f) - FMath::Max(0.f, Day.Highest - 1.f) * 0.045f;
		Deep = FMath::Max(0.f, Deep);
	}
	return Deep;
}

float CityCalendar::Snowline(int32 Index)
{
	static const float Metres[12] = {900.f, 1000.f, 1400.f, 1800.f, 2300.f, 2900.f, 3300.f, 3400.f, 3000.f, 2400.f, 1600.f, 1100.f};
	const FCityDay Day = Get(Index);
	const float At = Day.Month - 1 + (Day.Date - 15) / 30.f;
	const int32 A = FMath::FloorToInt(At);
	return FMath::Lerp(Metres[(A + 12) % 12], Metres[(A + 1) % 12], At - A);
}

bool CityCalendar::IsFeast(const FCityDay& Day) { return Day.Weekday == 6 || Day.Italian; }

bool CityCalendar::IsSchool(const FCityDay& Day)
{
	const bool bHolidays = Day.Index >= Number(6, 10) && Day.Index < Number(9, 13);
	const bool bChristmas = Day.Index >= Number(12, 23) || Day.Index < Number(1, 7);
	return !bHolidays && !bChristmas && Day.Weekday < 5 && !IsFeast(Day);
}

bool CityCalendar::IsMatch(const FCityDay& Day)
{
	return Day.Weekday == 6 && !Day.Italian && (Day.Index >= Number(8, 22) || Day.Index <= Number(5, 23));
}

float CityCalendar::Kickoff() { return 15.f; }

bool CityCalendar::IsMarket(const FCityDay& Day, float Hour)
{
	return !IsFeast(Day) && Hour >= 7.f && Hour < (Day.Weekday == 5 ? 19.f : 14.f);
}

float CityCalendar::Temperature(const FCityDay& Day, float Hour)
{
	// coldest before dawn, warmest at three in the afternoon
	const float Warm = 0.5f + 0.5f * FMath::Cos((Hour - 15.f) / 24.f * 2.f * PI);
	return FMath::Lerp(Day.Lowest, Day.Highest, Warm);
}

float CityCalendar::Sun(int32 Index) { return -23.44f * FMath::Cos(2.f * PI * (Index + 10.5f) / 365.f); }

float CityCalendar::Noon(int32 Index)
{
	const int32 D = Wrap(Index);
	return D >= Number(3, 28) && D < Number(10, 31) ? 13.5f : 12.5f;
}

float CityCalendar::Autumn(int32 Index)
{
	const float D = float(Wrap(Index));
	// the new leaves are light, and darken by June
	const float Fresh = D < Number(3, 10) || D > Number(6, 15) ? 0.f : 1.f - FMath::SmoothStep(float(Number(5, 1)), float(Number(6, 15)), D);
	return FMath::SmoothStep(float(Number(9, 25)), float(Number(11, 5)), D) + (D < Number(3, 1) ? 1.f : 0.f) - Fresh;
}

float CityCalendar::Bare(int32 Index)
{
	const float D = float(Wrap(Index));
	return D > Number(8, 1) ? FMath::SmoothStep(float(Number(10, 20)), float(Number(12, 5)), D) : 1.f - FMath::SmoothStep(float(Number(3, 15)), float(Number(4, 20)), D);
}

FString CityCalendar::Name(const FCityDay& Day, bool bItalian)
{
	static const TCHAR* const Week[2][7] = {{TEXT("Mon"), TEXT("Tue"), TEXT("Wed"), TEXT("Thu"), TEXT("Fri"), TEXT("Sat"), TEXT("Sun")},
		{TEXT("lun"), TEXT("mar"), TEXT("mer"), TEXT("gio"), TEXT("ven"), TEXT("sab"), TEXT("dom")}};
	static const TCHAR* const Months[2][12] = {{TEXT("January"), TEXT("February"), TEXT("March"), TEXT("April"), TEXT("May"), TEXT("June"), TEXT("July"),
												   TEXT("August"), TEXT("September"), TEXT("October"), TEXT("November"), TEXT("December")},
		{TEXT("gennaio"), TEXT("febbraio"), TEXT("marzo"), TEXT("aprile"), TEXT("maggio"), TEXT("giugno"), TEXT("luglio"), TEXT("agosto"), TEXT("settembre"),
			TEXT("ottobre"), TEXT("novembre"), TEXT("dicembre")}};
	const int32 L = bItalian ? 1 : 0;
	const FString Date = FString::Printf(TEXT("%s %d %s"), Week[L][Day.Weekday], Day.Date, Months[L][Day.Month - 1]);
	return Day.Italian ? Date + TEXT(", ") + (bItalian ? Day.Italian : Day.English) : Date;
}

namespace
{
	float Hump(float Hour, float At, float Wide) { return FMath::Exp(-FMath::Square((Hour - At) / Wide)); }
}

float CityCalendar::Crowd(const FCityDay& Day, float Hour, float Rain)
{
	const bool bFeast = IsFeast(Day);
	const bool bChristmas = Day.Month == 12 && Day.Date >= 6 && Day.Date <= 24;
	float Many = bFeast ? 0.08f + 0.7f * Hump(Hour, 11.5f, 2.2f) + 0.95f * Hump(Hour, 17.5f, 2.8f)
						: 0.08f + 0.85f * Hump(Hour, 8.f, 1.2f) + 0.7f * Hump(Hour, 11.f, 2.2f) + 0.55f * Hump(Hour, 14.f, 1.6f) + 1.f * Hump(Hour, 18.f, 2.2f);
	const float T = Temperature(Day, Hour);
	const bool bSummer = Day.Month >= 6 && Day.Month <= 8;
	Many += (bSummer || Day.Weekday == 4 || Day.Weekday == 5 ? 0.45f : 0.2f) * Hump(Hour, 21.5f, 1.9f); // out in the evening
	Many *= 1.f - 0.55f * Rain;
	Many *= 1.f - 0.6f * FMath::SmoothStep(28.f, 33.f, T);
	Many *= 1.f - 0.35f * (1.f - FMath::SmoothStep(-3.f, 5.f, T));
	if (Day.Month == 8)
	{
		Many *= Day.Date >= 7 && Day.Date <= 24 ? 0.45f : 0.7f; // the city is at the seaside
	}
	return FMath::Clamp(Many * (bChristmas ? 1.25f : 1.f), 0.04f, 1.2f);
}

EErrand CityCalendar::Errand(const FCityDay& Day, float Hour, float Rain, float Dice)
{
	const bool bFeast = IsFeast(Day), bWork = !bFeast && Day.Weekday < 5;
	const float T = Temperature(Day, Hour), Dry = 1.f - Rain, Mild = FMath::SmoothStep(0.f, 12.f, T) * (1.f - FMath::SmoothStep(29.f, 33.f, T));
	const bool bChristmas = Day.Month == 12 && Day.Date >= 6 && Day.Date <= 24;
	float Share[int32(EErrand::Num)] = {};
	Share[int32(EErrand::Stroll)] = 0.7f + (bFeast ? 0.9f : 0.f) * Dry;
	Share[int32(EErrand::Work)] = bWork ? 2.6f * Hump(Hour, 8.2f, 1.f) + 1.7f * Hump(Hour, 18.f, 1.1f) + 0.4f * Hump(Hour, 13.f, 1.f) : 0.08f;
	Share[int32(EErrand::School)] = IsSchool(Day) ? 2.f * Hump(Hour, 7.9f, 0.5f) + 1.8f * Hump(Hour, 13.6f, 0.8f) + 0.6f * Hump(Hour, 16.6f, 0.6f) : 0.f;
	Share[int32(EErrand::Shop)] = (bFeast ? 0.25f : 1.f) * (Hump(Hour, 10.7f, 2.f) + 0.9f * Hump(Hour, 17.8f, 1.6f)) + (bChristmas ? 1.2f * Hump(Hour, 17.f, 3.f) : 0.f);
	Share[int32(EErrand::Dog)] = 0.12f + 0.55f * Hump(Hour, 7.3f, 1.f) + 0.6f * Hump(Hour, 19.5f, 1.6f) + 0.35f * Hump(Hour, 22.5f, 1.2f); // whatever the weather
	Share[int32(EErrand::Pram)] = Dry * Mild * (0.6f * Hump(Hour, 10.5f, 1.6f) + 0.7f * Hump(Hour, 16.7f, 1.5f));
	Share[int32(EErrand::Run)] = FMath::Lerp(0.3f, 1.f, Dry) * FMath::Max(0.3f, Mild) * (0.45f * Hump(Hour, 7.f, 1.f) + 0.55f * Hump(Hour, 19.f, 1.4f) + (bFeast ? 0.7f * Hump(Hour, 10.f, 1.6f) : 0.f));
	Share[int32(EErrand::Bike)] = Dry * FMath::Max(0.25f, Mild) * (0.25f + (bWork ? 0.6f * Hump(Hour, 8.2f, 1.f) + 0.5f * Hump(Hour, 18.f, 1.2f) : 0.5f * Hump(Hour, 16.f, 2.5f)));
	Share[int32(EErrand::Phone)] = 0.35f;
	float Sum = 0.f;
	for (const float One : Share)
	{
		Sum += One;
	}
	Dice *= Sum;
	for (int32 i = 0; i < int32(EErrand::Num); ++i)
	{
		if ((Dice -= Share[i]) < 0.f)
		{
			return EErrand(i);
		}
	}
	return EErrand::Stroll;
}
