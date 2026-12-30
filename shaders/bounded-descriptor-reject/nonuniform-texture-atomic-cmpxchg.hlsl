uint main(float4 position : SV_Position, nointerpolation uint descriptor_index : TEXCOORD0) : SV_Target0
{
    RWTexture2D<uint> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    uint original;
    InterlockedCompareExchange(texture[int2(position.xy)], 0u, 1u, original);
    return original;
}
