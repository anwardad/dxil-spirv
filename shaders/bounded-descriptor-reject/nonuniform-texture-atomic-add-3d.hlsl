uint main(float4 position : SV_Position, nointerpolation uint descriptor_index : TEXCOORD0) : SV_Target0
{
    RWTexture3D<uint> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    uint original;
    InterlockedAdd(texture[int3(position.xyz)], 1u, original);
    return original;
}
