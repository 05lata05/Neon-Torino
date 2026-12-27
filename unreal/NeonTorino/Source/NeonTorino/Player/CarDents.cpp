#include "CarDents.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "StaticMeshResources.h"

DEFINE_LOG_CATEGORY_STATIC(LogCarDents, Log, All);

namespace
{
	constexpr float Fine = 6.f;     // cm: longer edges near a blow are split
	constexpr float Deep = 26.f;    // cm: the metal never goes further than this from its place
	constexpr float Pause = 0.25f;  // s between two blows

	// the same place always moves the same way, whatever part it belongs to: no gaps between the parts
	float Crumple(const FVector& P)
	{
		return FMath::PerlinNoise3D(P / 24.f) + 0.4f * FMath::PerlinNoise3D(P / 13.f + FVector(7.3f));
	}

	// 0 at From and To, 1 at Top
	float Bump(float X, float From, float Top, float To)
	{
		const float K = X < Top ? (X - From) / (Top - From) : (To - X) / (To - Top);
		return FMath::SmoothStep(0.f, 1.f, K);
	}

	FIntVector Cell(const FVector& P)
	{
		return FIntVector(FMath::RoundToInt(P.X * 10.f), FMath::RoundToInt(P.Y * 10.f), FMath::RoundToInt(P.Z * 10.f));
	}
}

UCarDents* UCarDents::Of(const UStaticMeshComponent* Body)
{
	if (Body)
	{
		for (USceneComponent* Child : Body->GetAttachChildren())
		{
			if (UCarDents* Dents = Cast<UCarDents>(Child))
			{
				return Dents;
			}
		}
	}
	return nullptr;
}

void UCarDents::Clear(UStaticMeshComponent* Body)
{
	if (UCarDents* Dents = Of(Body))
	{
		Dents->DestroyComponent();
		Body->SetVisibility(true, false);
	}
}

void UCarDents::Blow(TConstArrayView<UStaticMeshComponent*> Bodies, const FVector& Where, const FVector& Push, float Strength, float Width)
{
	FVector Start = Where;
	for (int32 i = 0; i < Bodies.Num(); ++i)
	{
		UStaticMeshComponent* Body = Bodies[i];
		if (!Body || !Body->GetStaticMesh() || Push.IsNearlyZero())
		{
			return;
		}
		UCarDents* Dents = Of(Body);
		if (!Dents)
		{
			Dents = NewObject<UCarDents>(Body->GetOwner());
			Dents->SetupAttachment(Body);
			Dents->SetMobility(EComponentMobility::Movable);
			Dents->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			if (!Dents->Copy(Body))
			{
				Dents->DestroyComponent();
				return;
			}
			Dents->RegisterComponent();
			Dents->SetCustomPrimitiveDataFloat(0, 1.f); // lights on, as the body it stands for
		}
		const float Now = float(Body->GetWorld()->GetTimeSeconds());
		if (Now - Dents->LastBlow < Pause)
		{
			return;
		}
		Dents->LastBlow = Now;
		const FTransform Car = Body->GetComponentTransform();
		FVector N = Car.InverseTransformVectorNoScale(Push);
		N.Z *= 0.3f; // metal is pushed in, hardly up or down
		N = N.GetSafeNormal();
		FVector P = Car.InverseTransformPosition(Start);
		if (i == 0 && !Dents->Meet(P, N, Strength, Width))
		{
			return;
		}
		Start = Car.TransformPosition(P);
		Dents->Dent(P, N, Strength, Width);
		UE_LOG(LogCarDents, Verbose, TEXT("%s: blow of %.1f m/s at %s, %.0f cm wide, felt at %s"), *Body->GetStaticMesh()->GetName(), Strength, *P.ToCompactString(), Width, *Car.InverseTransformPosition(Where).ToCompactString());
		Dents->Show();
		Body->SetVisibility(false, false);
	}
}

void UCarDents::Old(TConstArrayView<UStaticMeshComponent*> Bodies, float Health)
{
	if (Bodies.IsEmpty() || !Bodies[0] || !Bodies[0]->GetStaticMesh() || Health > 97.f)
	{
		return;
	}
	const FBox Box = Bodies[0]->GetStaticMesh()->GetBoundingBox();
	const FTransform Car = Bodies[0]->GetComponentTransform();
	const FVector Places[] = {{1.f, 0.55f, 0.45f}, {-1.f, -0.4f, 0.45f}, {0.35f, 1.f, 0.5f}, {1.f, -0.7f, 0.5f}, {-0.3f, -1.f, 0.5f}};
	const int32 Num = FMath::Clamp(FMath::CeilToInt((100.f - Health) / 20.f), 1, 5);
	for (int32 i = 0; i < Num; ++i)
	{
		const FVector P(Places[i].X * Box.Max.X, Places[i].Y * Box.Max.Y, FMath::Lerp(Box.Min.Z, Box.Max.Z, Places[i].Z));
		const bool bEnd = FMath::Abs(Places[i].X) > 0.99f;
		const FVector N(bEnd ? -Places[i].X : 0.f, bEnd ? 0.f : -Places[i].Y, 0.f);
		Blow(Bodies, Car.TransformPosition(P), Car.TransformVectorNoScale(N), 6.f + 1.5f * i);
		for (const UStaticMeshComponent* Body : Bodies)
		{
			if (UCarDents* Dents = Of(Body))
			{
				Dents->LastBlow = -10.f;
			}
		}
	}
}

bool UCarDents::Copy(const UStaticMeshComponent* Body)
{
	const UStaticMesh* Mesh = Body->GetStaticMesh();
	const FStaticMeshRenderData* Data = Mesh->GetRenderData();
	if (!Data || Data->LODResources.IsEmpty())
	{
		return false;
	}
	const FStaticMeshLODResources& Lod = Data->LODResources[0];
	const FPositionVertexBuffer& Positions = Lod.VertexBuffers.PositionVertexBuffer;
	const FStaticMeshVertexBuffer& Rest = Lod.VertexBuffers.StaticMeshVertexBuffer;
	const FIndexArrayView Indices = Lod.IndexBuffer.GetArrayView();
	if (!Mesh->bAllowCPUAccess || !Positions.GetVertexData() || !Rest.GetTexCoordData() || Indices.Num() == 0)
	{
		UE_LOG(LogCarDents, Warning, TEXT("%s cannot be dented: import it again with unreal/scripts/import_art.py"), *Mesh->GetName());
		return false;
	}
	for (const FStaticMeshSection& Section : Lod.Sections)
	{
		FPart& Part = Parts.AddDefaulted_GetRef();
		UMaterialInterface* Material = Body->GetMaterial(Section.MaterialIndex);
		const FString Name = Material ? Material->GetName() : FString();
		Part.bGlass = Name.Contains(TEXT("Glass")) || Mesh->GetName().Contains(TEXT("Glass"));
		Part.bLamp = Name.Contains(TEXT("Light_"));
		TMap<uint32, int32> Mine;
		for (uint32 k = Section.FirstIndex; k < Section.FirstIndex + Section.NumTriangles * 3; ++k)
		{
			const uint32 V = Indices[k];
			int32& Own = Mine.FindOrAdd(V, INDEX_NONE);
			if (Own == INDEX_NONE)
			{
				Own = Part.At.Add(FVector(Positions.VertexPosition(V)));
				Part.Normal.Add(FVector(FVector3f(Rest.VertexTangentZ(V))));
				Part.UV.Add(FVector2D(Rest.GetVertexUV(V, 0)));
			}
			Part.Index.Add(Own);
		}
		Part.New = Part.At;
		SetMaterial(Parts.Num() - 1, Material);
	}
	Parts.AddDefaulted(); // broken glass
	SetMaterial(Parts.Num() - 1, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Materials/MI_Glass_Cracked.MI_Glass_Cracked")));
	return true;
}

namespace
{
	float ReachOf(float Strength, float Width) { return FMath::Clamp(FMath::Max(38.f + 3.2f * Strength, Width * 1.35f), 40.f, 130.f); } // cm

	float Beside(const FVector& V, const FVector& P, const FVector& N)
	{
		const FVector D = V - P;
		return float((D - N * FVector::DotProduct(D, N)).Size());
	}
}

bool UCarDents::Meet(FVector& P, const FVector& N, float Strength, float Width) const
{
	// the shape that touches is not exactly the one that is seen: the blow starts where the metal begins
	float First = 1e9f;
	float Side = 1e9f;
	if (FMath::Abs(N.Y) > 0.7f)
	{
		Side = 0.f;
		for (const FVector& V : Parts[0].At)
		{
			Side = FMath::Max(Side, V.Z < 85.0 ? float(FMath::Abs(V.Y)) + 1.f : 0.f);
		}
	}
	for (float Wide = ReachOf(Strength, Width) * 0.5f; First > 1e8f && Wide < 400.f; Wide *= 2.f)
	{
		for (const FPart& Part : Parts)
		{
			for (const FVector& V : Part.At)
			{
				// the mirrors stand out of the sides: the doors would hide behind them
				if (FMath::Abs(V.Y) < Side && Beside(V, P, N) < Wide)
				{
					First = FMath::Min(First, float(FVector::DotProduct(V - P, N)));
				}
			}
		}
	}
	P += N * (First < 1e8f ? First : 0.f);
	return First < 1e8f;
}

void UCarDents::Dent(const FVector& P, const FVector& N, float Strength, float Width)
{
	const float Depth = FMath::Clamp(1.6f * Strength, 3.f, 20.f);
	const float Reach = ReachOf(Strength, Width);
	const bool bEnd = FMath::Abs(N.X) > 0.7f; // front or back: the bonnet or the boot folds up
	const int32 Broken = Parts.Num() - 1;
	for (int32 i = 0; i < Broken; ++i)
	{
		Split(Parts[i], P, Reach);
	}
	if (Strength > 3.5f)
	{
		for (int32 i = 0; i < Broken; ++i)
		{
			if (Parts[i].bLamp)
			{
				Crack(Parts[i], P, Reach * 0.55f, false);
			}
			else if (Parts[i].bGlass && Strength > 5.f)
			{
				Crack(Parts[i], P, Reach * 1.1f, true);
			}
		}
	}
	for (int32 i = 0; i <= Broken; ++i)
	{
		FPart& Part = Parts[i];
		const float Give = i == 0 ? 1.f : 0.93f; // trims, plates and lamps lie on the metal: they stay in front of it
		bool bMoved = false;
		for (int32 v = 0; v < Part.At.Num(); ++v)
		{
			FVector& V = Part.At[v];
			const float Side = Beside(V, P, N) / Reach;
			const float In = FMath::Max(0.f, float(FVector::DotProduct(V - P, N)));
			const float Fold = Crumple(Part.New[v]);
			// a ridge across the bonnet, some 40 cm behind the blow; not under it, where the engine is
			const float Up = bEnd ? Depth * 0.55f * Bump(In, 8.f, 42.f, 95.f) * Bump(float(V.Y - P.Y), -Reach * 1.3f, 0.f, Reach * 1.3f)
				* FMath::Clamp(float(V.Z - 72.0) / 12.f, 0.f, 1.f) * (1.f + 0.5f * Fold) : 0.f;
			// what is first in the way goes in by Depth, what is behind is pressed together
			float Move = Side < 1.f ? FMath::Max(0.f, (Depth - In / 3.f) * FMath::Square(1.f - Side * Side * Side)) * Give : 0.f;
			if (Move + Up <= 0.05f)
			{
				continue;
			}
			Move = FMath::Max(0.f, Move * (1.f + 0.55f * Fold));
			V += N * Move + FVector(0.f, 0.f, 0.25f * Move * Fold + Up);
			const FVector Gone = (V - Part.New[v]).GetClampedToMaxSize(Deep);
			V = Part.New[v] + Gone;
			Deepest = FMath::Max(Deepest, float(Gone.Size()));
			bMoved = true;
		}
		if (bMoved)
		{
			Smooth(Part);
			Part.bChanged = true;
		}
	}
}

void UCarDents::Split(FPart& Part, const FVector& P, float Reach)
{
	// whether an edge is split depends only on its two ends: neighbours agree, also across two parts
	for (int32 Pass = 0; Pass < 5; ++Pass)
	{
		TMap<uint64, int32> Middles;
		auto Middle = [&](int32 A, int32 B)
		{
			const FVector M = (Part.New[A] + Part.New[B]) * 0.5;
			const FVector Here = (Part.At[A] + Part.At[B]) * 0.5;
			if (FVector::DistSquared(Part.New[A], Part.New[B]) < Fine * Fine * 1.7f || FMath::PointDistToSegmentSquared(P, Part.At[A], Part.At[B]) > Reach * Reach * 2.2f)
			{
				return int32(INDEX_NONE);
			}
			const uint64 Key = (uint64(FMath::Min(A, B)) << 32) | uint32(FMath::Max(A, B));
			if (const int32* Known = Middles.Find(Key))
			{
				return *Known;
			}
			const int32 New = Part.At.Add(Here);
			Part.New.Add(M);
			Part.Normal.Add((Part.Normal[A] + Part.Normal[B]).GetSafeNormal());
			Part.UV.Add((Part.UV[A] + Part.UV[B]) * 0.5);
			return Middles.Add(Key, New);
		};
		TArray<int32> Out;
		Out.Reserve(Part.Index.Num() * 2);
		for (int32 t = 0; t < Part.Index.Num(); t += 3)
		{
			const int32 V[3] = {Part.Index[t], Part.Index[t + 1], Part.Index[t + 2]};
			const int32 M[3] = {Middle(V[0], V[1]), Middle(V[1], V[2]), Middle(V[2], V[0])};
			const int32 Num = (M[0] >= 0) + (M[1] >= 0) + (M[2] >= 0);
			if (Num == 0)
			{
				Out.Append({V[0], V[1], V[2]});
			}
			else if (Num == 3)
			{
				Out.Append({V[0], M[0], M[2], M[0], V[1], M[1], M[2], M[1], V[2], M[0], M[1], M[2]});
			}
			else
			{
				// turned so that the first edge is split and, with two of them, the second one too
				int32 r = 0;
				while (M[r] < 0 || (Num == 2 && M[(r + 1) % 3] < 0))
				{
					++r;
				}
				const int32 A = V[r], B = V[(r + 1) % 3], C = V[(r + 2) % 3], AB = M[r], BC = M[(r + 1) % 3];
				if (Num == 1)
				{
					Out.Append({A, AB, C, AB, B, C});
				}
				else
				{
					Out.Append({AB, B, BC, A, AB, BC, A, BC, C});
				}
			}
		}
		const bool bDone = Out.Num() == Part.Index.Num();
		Part.Index = MoveTemp(Out);
		if (bDone)
		{
			return;
		}
		Part.bChanged = true;
	}
}

void UCarDents::Crack(FPart& Part, const FVector& P, float Reach, bool bWholePane)
{
	const int32 Num = Part.Index.Num() / 3;
	// panes: triangles that share a corner
	TArray<int32> Up;
	Up.SetNum(Part.At.Num());
	TMap<FIntVector, int32> Corner;
	for (int32 v = 0; v < Up.Num(); ++v)
	{
		Up[v] = Corner.FindOrAdd(Cell(Part.New[v]), v);
	}
	auto Find = [&Up](int32 v)
	{
		while (Up[v] != v)
		{
			v = Up[v] = Up[Up[v]];
		}
		return v;
	};
	for (int32 t = 0; bWholePane && t < Num; ++t)
	{
		Up[Find(Part.Index[t * 3])] = Find(Part.Index[t * 3 + 1]);
		Up[Find(Part.Index[t * 3 + 1])] = Find(Part.Index[t * 3 + 2]);
	}
	TMap<int32, int32> Struck; // pane -> its corner nearest to the blow
	for (int32 t = 0; t < Part.Index.Num(); ++t)
	{
		const int32 v = Part.Index[t];
		if (FVector::DistSquared(Part.At[v], P) < Reach * Reach)
		{
			int32& Near = Struck.FindOrAdd(bWholePane ? Find(v) : 0, v);
			if (FVector::DistSquared(Part.At[v], P) < FVector::DistSquared(Part.At[Near], P))
			{
				Near = v;
			}
		}
	}
	if (Struck.IsEmpty())
	{
		return;
	}
	FPart& Broken = Parts.Last();
	for (const TPair<int32, int32>& Pane : Struck)
	{
		TArray<int32> Taken, Left;
		FVector Mean = FVector::ZeroVector, Out = FVector::ZeroVector;
		for (int32 t = 0; t < Part.Index.Num(); t += 3)
		{
			const int32 A = Part.Index[t], B = Part.Index[t + 1], C = Part.Index[t + 2];
			const FVector Centre = (Part.At[A] + Part.At[B] + Part.At[C]) / 3.0;
			const bool bIn = bWholePane ? Find(A) == Pane.Key : FVector::DistSquared(Centre, P) < Reach * Reach;
			(bIn ? Taken : Left).Append({A, B, C});
			if (bIn)
			{
				Mean += Centre;
				Out += Part.Normal[A];
			}
		}
		if (Taken.IsEmpty())
		{
			continue;
		}
		Mean /= Taken.Num() / 3;
		Out = Out.GetSafeNormal(1e-4, FVector::UpVector);
		// the web of cracks (centre of the texture, 2 m wide: art/tools/build_textures.py) starts between the blow and the middle
		const FVector Heart = FMath::Lerp(Part.New[Pane.Value], Mean, 0.4);
		FVector X, Y;
		Out.FindBestAxisVectors(X, Y);
		TMap<int32, int32> Mine;
		for (const int32 v : Taken)
		{
			int32& Own = Mine.FindOrAdd(v, INDEX_NONE);
			if (Own == INDEX_NONE)
			{
				const FVector D = Part.New[v] - Heart;
				Own = Broken.At.Add(Part.At[v]);
				Broken.New.Add(Part.New[v]);
				Broken.Normal.Add(Part.Normal[v]);
				Broken.UV.Add(FVector2D(1.0 + FVector::DotProduct(D, X) * 0.01, 1.0 + FVector::DotProduct(D, Y) * 0.01));
			}
			Broken.Index.Add(Own);
		}
		Part.Index = MoveTemp(Left);
	}
	Part.bChanged = Broken.bChanged = true;
}

void UCarDents::Smooth(FPart& Part)
{
	TArray<FVector> Sum;
	Sum.Init(FVector::ZeroVector, Part.At.Num());
	TBitArray<> Moved(false, Part.At.Num());
	for (int32 v = 0; v < Part.At.Num(); ++v)
	{
		Moved[v] = !Part.At[v].Equals(Part.New[v], 0.05);
	}
	for (int32 t = 0; t < Part.Index.Num(); t += 3)
	{
		const int32 A = Part.Index[t], B = Part.Index[t + 1], C = Part.Index[t + 2];
		if (Moved[A] || Moved[B] || Moved[C])
		{
			const FVector Flat = FVector::CrossProduct(Part.At[C] - Part.At[A], Part.At[B] - Part.At[A]); // Unreal: left handed
			Sum[A] += Flat;
			Sum[B] += Flat;
			Sum[C] += Flat;
		}
	}
	for (int32 v = 0; v < Part.At.Num(); ++v)
	{
		if (Moved[v] && !Sum[v].IsNearlyZero())
		{
			Part.Normal[v] = Sum[v].GetSafeNormal();
		}
	}
}

void UCarDents::Show()
{
	for (int32 i = 0; i < Parts.Num(); ++i)
	{
		FPart& Part = Parts[i];
		if (Part.bChanged)
		{
			if (Part.Index.IsEmpty())
			{
				ClearMeshSection(i);
			}
			else
			{
				CreateMeshSection(i, Part.At, Part.Index, Part.Normal, Part.UV, TArray<FColor>(), TArray<FProcMeshTangent>(), false);
			}
			Part.bChanged = false;
		}
	}
}
