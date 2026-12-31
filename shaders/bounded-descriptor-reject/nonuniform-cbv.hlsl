struct Constants
{
    float4 value;
};

float4 main(float4 position : SV_Position, nointerpolation uint descriptor_index : TEXCOORD0) : SV_Target
{
    ConstantBuffer<Constants> cb = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    return cb.value;
}
