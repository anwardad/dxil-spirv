cbuffer DescriptorIndices : register(b0)
{
    uint texture_index;
    uint sampler_index;
};

float4 main(float2 uv : TEXCOORD0) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(texture_index)];
    SamplerState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(sampler_index)];
    return texture.Sample(sampler, uv);
}
