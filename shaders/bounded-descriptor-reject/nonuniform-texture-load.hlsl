float4 main(float4 position : SV_Position, nointerpolation uint descriptor_index : TEXCOORD0) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    return texture.Load(int3(int2(position.xy), 0));
}
