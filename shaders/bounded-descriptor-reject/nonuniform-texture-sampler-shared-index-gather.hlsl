float4 main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    SamplerState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    return texture.GatherRed(sampler, uv);
}
