#include "CarSpecs.h"

#include "Transit/CarModels.h"

const FCarSpec& UCarSpecs::Of(int32 Model)
{
	static const FCarSpec Plain;
	if (Model >= 0 && Model < CarModels::Num)
	{
		const TCHAR* Name = CarModels::Get(Model).Name;
		for (const FCarSpec& Spec : GetDefault<UCarSpecs>()->Cars)
		{
			if (Spec.Name == Name)
			{
				return Spec;
			}
		}
	}
	return Plain;
}

int32 UCarSpecs::Pick(float Unit)
{
	// models not imported yet (unreal/scripts/import_art.py) are left out, unless none is
	float Shares[CarModels::Num], Sum = 0.f;
	for (int32 i = 0; i < CarModels::Num; ++i)
	{
		const float Share = Of(i).Traffic;
		Shares[i] = Share > 0.f && CarModels::LoadBody(i) ? Share : 0.f;
		Sum += Shares[i];
	}
	float Left = Unit * Sum;
	int32 Last = 0;
	for (int32 i = 0; i < CarModels::Num; ++i)
	{
		if (Shares[i] > 0.f)
		{
			Last = i;
			if ((Left -= Shares[i]) < 0.f)
			{
				break;
			}
		}
	}
	return Last;
}
