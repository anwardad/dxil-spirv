uint main(float4 position : SV_Position, nointerpolation uint descriptor_index : TEXCOORD0) : SV_Target0
{
    RWTexture2DArray<uint> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    uint original;
    InterlockedAdd(texture[int3(position.xy, 0)], 1u, original);
    return original;
}
