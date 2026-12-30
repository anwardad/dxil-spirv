uint main(float4 position : SV_Position, nointerpolation uint descriptor_index : TEXCOORD0) : SV_Target0
{
    RWTexture2D<int> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    int original;
    InterlockedMax(texture[int2(position.xy)], 1, original);
    return asuint(original);
}
